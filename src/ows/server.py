"""Tiny JSON API (stdlib only).  PYTHONPATH=src python3 -m ows.server [port]

GET /api/lemma/G4637
GET /api/concordance/G1343?book=Mat
GET /api/wheel/G4637?book=&versions=BSB,ULT,UST,TAGNT
GET /api/verse/Jhn/1/14
GET /api/sources
GET /api/guide/Jhn.1.1-18
GET /api/browse?q=[{"entity":"G4074G"},{"lemma":"G25","mood":"imperative"}]
GET /api/entity/G4074G
GET /api/study/G4637
GET /api/passage/Mat.5.1-7.29?mood=imperative  (any morph field as a filter)
"""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import json as _json
from . import api, filters, guide, browse, factbook, study


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode('utf8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        parts = [p for p in u.path.split('/') if p]
        con = api.connect()
        try:
            if parts[:1] != ['api'] or len(parts) < 2:
                return self._send(404, {'error': 'not found'})
            kind = parts[1]
            versions = tuple(q['versions'].split(',')) if q.get('versions') else None
            book = q.get('book') or None
            if kind == 'lemma' and len(parts) == 3:
                r = api.lemma(con, parts[2])
                return self._send(200 if r else 404, r or {'error': 'no such lemma'})
            if kind == 'concordance' and len(parts) == 3:
                return self._send(200, api.concordance(con, parts[2], book, *( [versions] if versions else [])))
            if kind == 'wheel' and len(parts) == 3:
                return self._send(200, api.wheel(con, parts[2], book, *( [versions] if versions else [])))
            if kind == 'verse' and len(parts) == 5:
                return self._send(200, api.verse(con, parts[2], int(parts[3]), int(parts[4])))
            if kind == 'guide' and len(parts) == 3:
                return self._send(200, guide.guide(con, parts[2]))
            if kind == 'passage' and len(parts) == 3:
                where = {k: v for k, v in q.items() if k in ('pos', 'tense', 'voice', 'mood', 'person', 'case',
                                                            'number', 'gender', 'strongs')}
                rules = [{'name': 'match', 'where': where}] if where else []
                return self._send(200, filters.passage(con, parts[2], rules))
            if kind == 'browse':
                return self._send(200, browse.search(con, _json.loads(q.get('q', '[]')), limit=200))
            if kind == 'entity' and len(parts) == 3:
                r = factbook.entry(con, parts[2])
                return self._send(200 if r else 404, r or {'error': 'no such entity'})
            if kind == 'study' and len(parts) == 3:
                r = study.study(con, parts[2])
                return self._send(200 if r else 404, r or {'error': 'no such lemma'})
            if kind == 'sources':
                return self._send(200, api.sources(con))
            return self._send(404, {'error': 'not found'})
        except ValueError as e:
            return self._send(400, {'error': str(e)})
        finally:
            con.close()

    def log_message(self, *a):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print('Open Bible API on http://127.0.0.1:%d/api/wheel/G4637' % port)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()


if __name__ == '__main__':
    main()
