"""L'aplicació de les proves de pantalles (web/pantalles): dades buides en una carpeta d'usar i llençar i models falsos.

    python tests/servidor_pantalles.py CARPETA PANTALLES

Escriu una línia amb l'adreça i com s'hi entra, i s'atura quan es tanca la seva entrada: si qui l'ha engegada mor, no
queda res obert. No toca mai les dades del propietari.
"""
import json
import secrets
import socket
import sys
from pathlib import Path
from threading import Thread

import uvicorn
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fauna import api, filtres  # noqa: E402
from fauna.avisos import carrega_noms  # noqa: E402
from fauna.basedades import BaseDades  # noqa: E402
from fauna.classificacio import carrega_classificacio  # noqa: E402
from fauna.cua import Treballador  # noqa: E402
from fauna.fitxes import carrega_fitxes  # noqa: E402
from fauna.identificador import LLOCS, carrega_llistes  # noqa: E402
from fauna.usuaris import resum_clau  # noqa: E402
from tests.test_api import DetectorFals, analitzador_fals  # noqa: E402

OCELL_COCO = 16
AMPLE_ESTOL = 1200


class Detector(DetectorFals):
    """Un ocell a cada imatge, sempre al mateix lloc. A la foto més ampla, dos."""

    def deteccions(self, imatge, *_, **__):
        w, h = imatge.size
        un = ("ocell", (w * 0.3, h * 0.3, w * 0.7, h * 0.7), 0.9)
        return [un, ("ocell", (0, 0, w * 0.2, h * 0.3), 0.9)] if w == AMPLE_ESTOL else [un]

    def numeros(self, imatges, llindar):
        return [[(OCELL_COCO, caixa, 0.9)] for imatge in imatges for _, caixa, _ in self.deteccions(imatge)]


def main():
    llistes = {lloc: carrega_llistes(lloc) for lloc in LLOCS}

    def analitzador():
        fals = analitzador_fals(Detector())
        fals.llistes = llistes
        return fals

    carpeta, pantalles = Path(sys.argv[1]), Path(sys.argv[2])
    filtres.CARPETA = carpeta / "filtres"
    foto = Image.new("RGB", (900, 600), (170, 200, 215))
    ImageDraw.Draw(foto).ellipse((300, 200, 600, 400), fill=(60, 50, 40))
    foto.save(carpeta / "foto.jpg")
    foto.resize((AMPLE_ESTOL, 800)).save(carpeta / "estol.jpg")
    foto.resize((6000, 4000)).save(carpeta / "gran.jpg")  # més que el que accepta el servidor

    bd, clau = BaseDades(carpeta / "resultats" / "fauna.db"), secrets.token_urlsafe(12)
    bd.crea_usuari("Prova", resum_clau(clau))
    treballador = Treballador(bd, carpeta / "entrades", carpeta / "resultats", analitzador)
    app = api.crea_app(bd, treballador, llistes, carrega_noms(), carrega_classificacio(), pantalles, fitxes=carrega_fitxes())

    port = socket.create_server(("127.0.0.1", 0))
    servidor = uvicorn.Server(uvicorn.Config(app, log_level="warning"))

    def espera_el_final():
        sys.stdin.read()
        servidor.should_exit = True

    Thread(target=espera_el_final, daemon=True).start()
    print(json.dumps({"adreca": f"http://127.0.0.1:{port.getsockname()[1]}", "usuari": "Prova", "clau": clau,
                      "foto": str(carpeta / "foto.jpg"), "estol": str(carpeta / "estol.jpg"),
                      "gran": str(carpeta / "gran.jpg")}), flush=True)
    servidor.run(sockets=[port])


if __name__ == "__main__":
    main()
