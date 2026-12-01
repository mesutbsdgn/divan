#!/usr/bin/env python3
"""Research-source URL checker. Requires Scrapling in the selected interpreter."""
import argparse
import concurrent.futures
import http.server
import sys
import threading

from scrapling.fetchers import Fetcher
from kaynak_oku import classify, extract_date, iso_date


def check_url(url, timeout, dynamic=False):
    if "..." in url or "\u2026" in url:
        return classify(url)
    response = None
    try:
        response = Fetcher.get(url, timeout=timeout, stealthy_headers=False)
        if len(response.get_all_text() or "") < 200 and dynamic:
            from scrapling.fetchers import DynamicFetcher
            response = DynamicFetcher.fetch(url, headless=True, network_idle=True, google_search=False)
        return classify(url, response=response)
    except Exception as exc:
        return classify(url, response=response, error=exc)


def self_test():
    pages = {
        "/live": (200, '<html><head><title>Live</title><meta property="article:published_time" content="2025-03-04"></head><body>' + "x" * 250 + "</body></html>", {}),
        "/missing": (404, "gone", {}),
        "/soft": (200, "<title>Page not found</title>Nothing here", {}),
        "/forbidden": (403, "no", {}),
        "/json": (200, '<title>JSON</title><script type="application/ld+json">{"dateModified":"2024-06-07"}</script>' + "x" * 250, {}),
        "/modified": (200, "<title>Modified</title>" + "x" * 250, {"Last-Modified": "Wed, 21 Oct 2015 07:28:00 GMT"}),
    }
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            status, body, headers = pages[self.path]
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body.encode())
        def log_message(self, *_):
            pass
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    except OSError as exc:
        print(f"FAIL sina sunucusu açılamadı: {type(exc).__name__}")
        return 1
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    specs = [("live", "canli", "2025-03-04", None), ("missing", "olu", None, None),
             ("soft", "yumusak404", None, None), ("forbidden", "dogrulanamadi", None, None),
             ("json", "canli", "2024-06-07", None), ("modified", "canli", "2015-10-21", "last-modified")]
    fails = 0
    try:
        for path, state, date, source in specs:
            result = check_url(base + "/" + path, 3)
            ok = result["durum"] == state and (date is None or result["tarih"] == date) and (source is None or result["tarih_kaynagi"] == source)
            print(f"{'PASS' if ok else 'FAIL'} {path}: {result['durum']} tarih={result['tarih']} kaynak={result['tarih_kaynagi']}")
            fails += not ok
    finally:
        server.shutdown()
        server.server_close()
    return 1 if fails else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", action="append", default=[])
    parser.add_argument("--azami", type=int, default=40)
    parser.add_argument("--zaman-asimi", type=int, default=15)
    parser.add_argument("--dinamik-azami", type=int, default=3)
    parser.add_argument("--sina", action="store_true")
    args = parser.parse_args()
    if args.sina:
        return self_test()
    urls = list(args.url)
    if not sys.stdin.isatty():
        urls.extend(line.strip() for line in sys.stdin if line.strip())
    urls = list(dict.fromkeys(urls))[:max(0, args.azami)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(check_url, url, args.zaman_asimi, i < max(0, args.dinamik_azami)) for i, url in enumerate(urls)]
        results = [future.result() for future in futures]
    for result in results:
        print(json.dumps(result, ensure_ascii=False))
    dead = sum(r["durum"] in ("olu", "yumusak404") for r in results)
    print(f"kaynak doğrulama: {len(results)} URL, {dead} ölü/yumuşak 404, {sum(r['durum']=='dogrulanamadi' for r in results)} doğrulanamadı", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
