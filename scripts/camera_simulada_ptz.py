"""Fa veure que hi ha una càmera ONVIF que gira i fa zoom, per provar fauna/ptz.py sense tenir-ne cap (RF-51).

Es mou a poc a poc, com una de veritat, i demana usuari i contrasenya si se n'hi posen. No dona vídeo. Només s'hi arriba des d'aquest ordinador.
Ús: .venv/Scripts/python scripts/camera_simulada_ptz.py [--port 8085]
"""
import argparse
import base64
import hashlib
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Thread

ESQUEMA, SOAP = "http://www.onvif.org/ver10/schema", "http://www.w3.org/2003/05/soap-envelope"


class Resposta(BaseHTTPRequestHandler):
    def do_POST(self):
        text = self.rfile.read(int(self.headers["Content-Length"])).decode()
        camera, codi = self.server, 200
        if camera.clau and not camera.coneix(text):
            codi, cos = 400, "<s:Fault><s:Code><s:Value>s:Sender</s:Value><s:Subcode><s:Value>ter:NotAuthorized</s:Value></s:Subcode></s:Code></s:Fault>"
        elif "<GetCapabilities" in text:
            # Com moltes càmeres darrere d'un encaminador, dona una adreça que des de fora no va.
            cos = "".join(f"<t:{n}><t:XAddr>http://10.0.0.9/onvif/{n}</t:XAddr></t:{n}>" for n in (("Media", "PTZ") if camera.es_mou else ("Media",)))
        elif "<GetProfiles" in text:
            cos = '<m:Profiles xmlns:m="http://www.onvif.org/ver10/media/wsdl" token="fix"/><m:Profiles xmlns:m="http://www.onvif.org/ver10/media/wsdl" token="gira"><t:PTZConfiguration/></m:Profiles>'
        elif "<AbsoluteMove" in text:
            x, y = (float(v) for v in re.search(r'<PanTilt [^>]*x="([^"]+)" y="([^"]+)"', text).groups())
            camera.ves((x, y, float(re.search(r'<Zoom [^>]*x="([^"]+)"', text)[1])))
            cos = ""
        else:
            (x, y, z), mou = camera.on(), camera.queda() > 0
            estat = "MOVING" if mou else "IDLE"
            cos = (f'<t:Position><t:PanTilt x="{x:.5f}" y="{y:.5f}"/><t:Zoom x="{z:.5f}"/></t:Position>'
                   f"<t:MoveStatus><t:PanTilt>{estat}</t:PanTilt><t:Zoom>{estat}</t:Zoom></t:MoveStatus>")
        dades = f'<s:Envelope xmlns:s="{SOAP}" xmlns:t="{ESQUEMA}"><s:Body><r>{cos}</r></s:Body></s:Envelope>'.encode()
        self.send_response(codi)
        self.send_header("Content-Length", str(len(dades)))
        self.end_headers()
        self.wfile.write(dades)

    def log_message(self, *_):
        pass


class CameraPtz(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=0, usuari="", clau="", velocitat=0.33, es_mou=True):
        """velocitat: part del recorregut per segon. 0,33 són uns 60 graus."""
        super().__init__(("127.0.0.1", port), Resposta)
        self.usuari, self.clau, self.velocitat, self.es_mou = usuari, clau, velocitat, es_mou
        self.pany, self.d_on, self.cap_a, self.sortida, self.ordres = Lock(), (0, 0, 0), (0, 0, 0), 0, []
        Thread(target=self.serve_forever, daemon=True).start()

    @property
    def adreca(self):
        return f"http://127.0.0.1:{self.server_address[1]}/onvif/device_service"

    def coneix(self, text):
        camps = {nom: re.search(rf"<\w+:{nom}(?: [^>]*)?>([^<]*)<", text) for nom in ("Username", "Password", "Nonce", "Created")}
        if not all(camps.values()):
            return False
        c = {nom: trobat[1] for nom, trobat in camps.items()}
        resum = hashlib.sha1(base64.b64decode(c["Nonce"]) + c["Created"].encode() + self.clau.encode()).digest()
        return c["Username"] == self.usuari and base64.b64encode(resum).decode() == c["Password"]

    def _triga(self):
        return max(abs(b - a) for a, b in zip(self.d_on, self.cap_a)) / self.velocitat

    def queda(self):
        return max(0, self.sortida + self._triga() - time.monotonic())

    def on(self):
        triga = self._triga()
        part = 1 if not triga else min(1, (time.monotonic() - self.sortida) / triga)
        return tuple(a + (b - a) * part for a, b in zip(self.d_on, self.cap_a))

    def ves(self, on):
        with self.pany:
            self.d_on, self.cap_a, self.sortida = self.on(), on, time.monotonic()
            self.ordres.append(on)

    def tanca(self):
        self.shutdown()
        self.server_close()


def main():
    opcions = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcions.add_argument("--port", type=int, default=8085)
    camera = CameraPtz(opcions.parse_args().port)
    print(f"Adreça: {camera.adreca}  (Ctrl+C per parar)", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        camera.tanca()


if __name__ == "__main__":
    main()
