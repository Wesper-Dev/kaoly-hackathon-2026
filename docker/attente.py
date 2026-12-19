"""Page d'attente, servie tant que l'image ne contient pas l'application complète.

Usage : python attente.py PORT "lots manquants"
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT, MANQUE = int(sys.argv[1]), sys.argv[2].split()

PAGE = f"""<!doctype html>
<html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relais</title>
<body style="font:18px/1.5 system-ui;max-width:34rem;margin:20vh auto;padding:0 1.5rem">
<h1>Relais arrive</h1>
<p>L'application est en cours de construction. Il manque encore : {", ".join(MANQUE)}.</p>
<p><small>Données 100 % synthétiques.</small></p>
</body></html>"""


class Attente(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/sante":
            self.repondre(200, "application/json", json.dumps({"etat": "attente", "manque": MANQUE}))
        elif self.path.startswith("/api/"):
            self.repondre(503, "application/json", json.dumps({"detail": "Application en construction"}))
        else:
            self.repondre(200, "text/html; charset=utf-8", PAGE)

    def repondre(self, code, type_mime, texte):
        corps = texte.encode()
        self.send_response(code)
        self.send_header("Content-Type", type_mime)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)


ThreadingHTTPServer(("0.0.0.0", PORT), Attente).serve_forever()
