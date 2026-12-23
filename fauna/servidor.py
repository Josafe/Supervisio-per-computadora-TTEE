"""Servidor local de les pàgines (panell i repàs). Només hi pot entrar aquest ordinador."""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PAGINES = Path(__file__).resolve().parent.parent / "scripts"


class Gestor(BaseHTTPRequestHandler):
    """Cada eina en fa una subclasse amb la seva pagina, llegeix() i escriu()."""

    pagina = None  # nom del fitxer HTML

    def llegeix(self, ruta, consulta):
        raise FileNotFoundError

    def escriu(self, ruta, dades):
        raise FileNotFoundError

    def respon(self, cos, tipus="application/json; charset=utf-8", codi=200):
        if not isinstance(cos, bytes):
            cos = json.dumps(cos, ensure_ascii=False).encode()
        self.send_response(codi)
        self.send_header("Content-Type", tipus)
        self.send_header("Content-Length", str(len(cos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(cos)

    def do_GET(self):
        self._aten(self._get)

    def do_POST(self):
        self._aten(self._post)

    def _aten(self, accio):
        # Sense això, una altra web oberta al navegador podria fer peticions aquí.
        port = self.server.server_port
        if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            return self.respon({"error": "amfitrió no permès"}, codi=403)
        try:
            accio()
        except (ValueError, KeyError, TypeError, IndexError) as error:
            self.respon({"error": str(error)}, codi=400)
        except FileNotFoundError:
            self.respon({"error": "no existeix"}, codi=404)
        except OSError as error:
            self.respon({"error": f"no s'ha pogut llegir o desar: {error}"}, codi=500)

    def _get(self):
        adreca = urlparse(self.path)
        if adreca.path == "/":
            self.respon((PAGINES / self.pagina).read_bytes(), "text/html; charset=utf-8")
        elif adreca.path == "/estil.css":
            self.respon((PAGINES / "estil.css").read_bytes(), "text/css; charset=utf-8")
        else:
            self.llegeix(adreca.path, {k: v[0] for k, v in parse_qs(adreca.query).items()})

    def _post(self):
        if self.headers.get_content_type() != "application/json":
            return self.respon({"error": "cal enviar JSON"}, codi=415)
        mida = int(self.headers.get("Content-Length", 0))
        if not 0 < mida <= 1_000_000:
            raise ValueError("mida incorrecta")
        self.escriu(self.path, json.loads(self.rfile.read(mida)))

    def log_message(self, *_):
        pass


def numero(valor, quants):
    """Converteix el valor en un índex vàlid."""
    i = int(valor)
    if not 0 <= i < quants:
        raise ValueError("aquesta imatge no existeix")
    return i


def serveix(gestor, port):
    try:
        servidor = ThreadingHTTPServer(("127.0.0.1", port), gestor)
    except OSError as error:
        sys.exit(f"No es pot obrir el port {port}: {error}. Prova'n un altre amb --port.")
    print(f"Obre http://localhost:{port} (Ctrl+C per tancar)", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
