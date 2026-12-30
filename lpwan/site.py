"""Ouvrir le site sur cet ordinateur : python -m lpwan.site [port]"""
import sys
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "site"


class Handler(SimpleHTTPRequestHandler):
    # Sous Windows, le type des fichiers .js dépend du registre et peut empêcher la page de démarrer.
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".woff2": "font/woff2"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *_):
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 64     # la page demande tous ses fichiers à la fois ; la limite d'origine est de 5


def serve(port: int = 8000) -> Server:
    return Server(("127.0.0.1", port), partial(Handler, directory=FOLDER))


if __name__ == "__main__":
    with serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8000) as server:
        address = f"http://127.0.0.1:{server.server_port}"
        print(f"Le site est ouvert sur {address} (Ctrl+C pour arrêter)")
        webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
