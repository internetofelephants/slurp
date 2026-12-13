# The dev server: python's http.server, but telling browsers not to cache anything, so a phone (or
# any browser) never mixes an old index.html with a new main.js. Port from $PORT, else 8321.
# It also answers Range requests (part of a file), which http.server doesn't: the soundtrack is
# streamed, and a browser can only jump to a point in a streamed file by asking for that part.
import http.server, os, re, sys

class NoCache(http.server.SimpleHTTPRequestHandler):
    part = None   # bytes still to send, when answering a Range request

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Accept-Ranges', 'bytes')
        super().end_headers()

    def send_head(self):
        self.part = None
        path = self.translate_path(self.path)
        m = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', '').strip())
        if not m or not (m[1] or m[2]) or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        if m[1]:
            start, end = int(m[1]), min(int(m[2]), size - 1) if m[2] else size - 1
        else:   # bytes=-n: the last n bytes
            start, end = max(size - int(m[2]), 0), size - 1
        if start > end or start >= size:
            self.send_response(416)
            self.send_header('Content-Range', f'bytes */{size}')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return None
        f = open(path, 'rb')
        f.seek(start)
        self.part = end - start + 1
        self.send_response(206)
        self.send_header('Content-type', self.guess_type(path))
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(self.part))
        self.end_headers()
        return f

    def copyfile(self, source, outputfile):
        if self.part is None:
            return super().copyfile(source, outputfile)
        left = self.part
        while left > 0:
            chunk = source.read(min(65536, left))
            if not chunk:
                break
            outputfile.write(chunk)
            left -= len(chunk)

port = int(os.environ.get('PORT', '8321'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
http.server.ThreadingHTTPServer(('', port), NoCache).serve_forever()
