# The dev server: python's http.server, but telling browsers not to cache anything, so a phone (or
# any browser) never mixes an old index.html with a new main.js. Port from $PORT, else 8321.
import http.server, os, sys

class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

port = int(os.environ.get('PORT', '8321'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
http.server.ThreadingHTTPServer(('', port), NoCache).serve_forever()
