"""Fa veure que un vídeo és una càmera connectada (RTSP), per provar el directe sense tenir-ne cap (RF-25).

Ús: .venv/Scripts/python scripts/camera_simulada.py VIDEO [--port 8554] [--clau usuari:contrasenya]
El vídeo es repeteix sense parar, a la seva velocitat. Només s'hi arriba des d'aquest ordinador.
"""
import argparse
import base64
import socketserver
import struct
import time
from fractions import Fraction
from pathlib import Path
from threading import Thread

import av

RELLOTGE, RELLOTGE_SO, TROS = 90_000, 8_000, 1_400


def prepara(video, costat=1280, segons=60):
    """Retorna (paquets, durada, té so). Cada paquet: (segon, és so, dades). El so va en G.711, com a moltes càmeres."""
    paquets, durada = [], 0
    with av.open(str(video)) as entrada:
        origen = entrada.streams.video[0]
        ritme = Fraction(str(origen.average_rate or 25))
        mida = origen.codec_context.width, origen.codec_context.height
        escala = min(1, costat / max(mida))
        codi = av.CodecContext.create("libx264", "w")
        codi.width, codi.height = (int(m * escala) // 2 * 2 for m in mida)
        codi.pix_fmt, codi.framerate, codi.time_base = "yuv420p", ritme, 1 / ritme
        codi.options = {"preset": "ultrafast", "tune": "zerolatency", "g": str(max(1, round(ritme)))}
        for i, imatge in enumerate(entrada.decode(origen)):
            if i / ritme >= segons:
                break
            imatge = imatge.reformat(codi.width, codi.height, "yuv420p")
            imatge.pts, imatge.time_base, imatge.pict_type = i, 1 / ritme, 0
            paquets += [(float(i / ritme), False, bytes(p)) for p in codi.encode(imatge)]
            durada = float((i + 1) / ritme)
        paquets += [(durada, False, bytes(p)) for p in codi.encode(None)]
    with av.open(str(video)) as entrada:
        te_so = bool(entrada.streams.audio)
        if te_so:
            canvia, so = av.AudioResampler("s16", "mono", RELLOTGE_SO), b""
            mulaw = av.CodecContext.create("pcm_mulaw", "w")
            mulaw.sample_rate, mulaw.layout, mulaw.format = RELLOTGE_SO, "mono", "s16"
            for quadre in entrada.decode(audio=0):
                so += b"".join(bytes(p) for q in canvia.resample(quadre) for p in mulaw.encode(q))
                if len(so) >= durada * RELLOTGE_SO:
                    break
            paquets += [(i / RELLOTGE_SO, True, so[i:i + 320]) for i in range(0, int(durada * RELLOTGE_SO), 320) if so[i:i + 320]]
    return sorted(paquets, key=lambda p: p[0]), durada, te_so


def unitats(dades):
    """Les unitats H.264 d'un paquet, sense els codis que les separen."""
    return [u.rstrip(b"\0") for u in dades.replace(b"\0\0\0\1", b"\0\0\1").split(b"\0\0\1") if u]


class Connexio(socketserver.StreamRequestHandler):
    def handle(self):
        camera, ordre = self.server, self.rfile.readline()
        while ordre.strip():
            metode, adreca, _ = ordre.decode().split(maxsplit=2)
            camps = {}
            while (linia := self.rfile.readline().decode().strip()):
                nom, _, valor = linia.partition(":")
                camps[nom.lower()] = valor.strip()
            cos, resposta, codi = "", {"CSeq": camps.get("cseq", "0")}, "200 OK"
            if camera.clau and camps.get("authorization") != "Basic " + base64.b64encode(camera.clau.encode()).decode():
                codi, resposta["WWW-Authenticate"] = "401 Unauthorized", 'Basic realm="camera"'
            elif metode == "OPTIONS":
                resposta["Public"] = "OPTIONS, DESCRIBE, SETUP, PLAY, TEARDOWN, GET_PARAMETER"
            elif metode == "DESCRIBE":
                cos = camera.descripcio()
                resposta |= {"Content-Type": "application/sdp", "Content-Base": adreca.rstrip("/") + "/",
                             "Content-Length": str(len(cos))}
            elif metode == "SETUP":
                resposta |= {"Transport": camps["transport"], "Session": "1"}
            elif metode in ("PLAY", "GET_PARAMETER"):
                resposta["Session"] = "1"
            self.wfile.write("\r\n".join([f"RTSP/1.0 {codi}", *(f"{k}: {v}" for k, v in resposta.items()), "", cos]).encode())
            if metode == "TEARDOWN":
                return
            if metode == "PLAY":
                self.envia(camera)
                return
            ordre = self.rfile.readline()

    def envia(self, camera):
        self.compta = [0, 0]
        try:
            for segon, es_so, dades in camera.emet():
                if camera.tallada:
                    return
                if es_so:
                    self.rtp(1, 0, round(segon * RELLOTGE_SO), dades, False)
                    continue
                totes = unitats(dades)
                for i, unitat in enumerate(totes):
                    self.h264(unitat, round(segon * RELLOTGE), i == len(totes) - 1)
        except OSError:
            pass  # qui mirava ha penjat

    def h264(self, unitat, rellotge, ultima):
        if len(unitat) <= TROS:
            return self.rtp(0, 96, rellotge, unitat, ultima)
        cap, cos = unitat[0], unitat[1:]  # massa gran per a un sol paquet: FU-A (RFC 6184)
        for i in range(0, len(cos), TROS):
            final = i + TROS >= len(cos)
            marca = (0x80 if i == 0 else 0) | (0x40 if final else 0) | cap & 0x1F
            self.rtp(0, 96, rellotge, bytes([cap & 0xE0 | 28, marca]) + cos[i:i + TROS], ultima and final)

    def rtp(self, flux, tipus, rellotge, dades, marca):
        numero, self.compta[flux] = self.compta[flux], self.compta[flux] + 1
        paquet = struct.pack(">BBHII", 0x80, tipus | (0x80 if marca else 0), numero & 0xFFFF, rellotge & 0xFFFFFFFF, flux + 1) + dades
        self.wfile.write(b"$" + struct.pack(">BH", 2 * flux, len(paquet)) + paquet)


class CameraSimulada(socketserver.ThreadingTCPServer):
    allow_reuse_address, daemon_threads = True, True

    def __init__(self, video, port=0, clau="", velocitat=1):
        self.paquets, self.durada, self.te_so = prepara(video)
        self.velocitat = velocitat
        self._obre(port, clau)

    def _obre(self, port, clau):
        self.clau, self.tallada = clau, False
        super().__init__(("127.0.0.1", port), Connexio)
        Thread(target=self.serve_forever, daemon=True).start()

    def emet(self):
        """(segon, és so, dades) sense parar, cada paquet quan toca."""
        inici, volta = time.monotonic(), 0
        while not self.tallada:
            for moment, es_so, dades in self.paquets:
                segon = moment + volta * self.durada
                time.sleep(max(0, inici + segon / self.velocitat - time.monotonic()))
                yield segon, es_so, dades
            volta += 1

    @property
    def adreca(self):
        return f"rtsp://{self.clau + '@' if self.clau else ''}127.0.0.1:{self.server_address[1]}/directe"

    def descripcio(self):
        primeres = [u for u in unitats(self.paquets[0][2] if not self.paquets[0][1] else self.paquets[1][2]) if u[0] & 0x1F in (7, 8)]
        conjunts = ",".join(base64.b64encode(u).decode() for u in primeres)
        linies = ["v=0", "o=- 0 0 IN IP4 127.0.0.1", "s=camera", "c=IN IP4 0.0.0.0", "t=0 0", "m=video 0 RTP/AVP 96",
                  "a=rtpmap:96 H264/90000", f"a=fmtp:96 packetization-mode=1; sprop-parameter-sets={conjunts}", "a=control:0"]
        if self.te_so:
            linies += ["m=audio 0 RTP/AVP 0", "a=rtpmap:0 PCMU/8000", "a=control:1"]
        return "\r\n".join(linies) + "\r\n"

    def tanca(self):
        self.tallada = True
        self.shutdown()
        self.server_close()


class CameraViva(CameraSimulada):
    """El vídeo es dibuixa mentre s'emet: així ensenya el lloc cap on mira una càmera que es mou (RF-51)."""

    def __init__(self, on_mira, dibuixa, mida=(1920, 1080), ritme=10, retard=0.0, port=0, clau=""):
        """on_mira(): on és ara. dibuixa(on): la imatge PIL d'allà. retard: segons que tarda a sortir el que veu, com a les de veritat."""
        self.on_mira, self.dibuixa, self.mida, self.ritme, self.retard, self.te_so = on_mira, dibuixa, mida, ritme, retard, False
        self.paquets = [(0, False, bytes(p)) for p in self._codifica(self._codi(), dibuixa(on_mira()), 0)]
        self._obre(port, clau)

    def _codi(self):
        codi = av.CodecContext.create("libx264", "w")
        (codi.width, codi.height), codi.pix_fmt = self.mida, "yuv420p"
        codi.framerate, codi.time_base = self.ritme, Fraction(1, RELLOTGE)
        codi.options = {"preset": "ultrafast", "tune": "zerolatency", "g": str(self.ritme)}
        return codi

    @staticmethod
    def _codifica(codi, imatge, segon):
        quadre = av.VideoFrame.from_image(imatge).reformat(format="yuv420p")
        quadre.pts, quadre.time_base = round(segon * RELLOTGE), Fraction(1, RELLOTGE)
        return codi.encode(quadre)

    def emet(self):
        codi, inici, llocs, vist, imatge = self._codi(), time.monotonic(), [], None, None
        while not self.tallada:
            segon = time.monotonic() - inici
            llocs.append((segon, self.on_mira()))
            while len(llocs) > 1 and llocs[1][0] <= segon - self.retard:
                llocs.pop(0)
            if llocs[0][1] != vist:
                vist = llocs[0][1]
                imatge = self.dibuixa(vist)
            for paquet in self._codifica(codi, imatge, segon):
                yield segon, False, bytes(paquet)
            time.sleep(max(0, inici + segon + 1 / self.ritme - time.monotonic()))


def main():
    opcions = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcions.add_argument("video", type=Path)
    opcions.add_argument("--port", type=int, default=8554)
    opcions.add_argument("--clau", default="", help="usuari:contrasenya inventats, per provar que es demanen")
    triades = opcions.parse_args()
    camera = CameraSimulada(triades.video, triades.port, triades.clau)
    print(f"Adreça per posar a la càmera: rtsp://127.0.0.1:{triades.port}/directe  (Ctrl+C per parar)", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        camera.tanca()


if __name__ == "__main__":
    main()
