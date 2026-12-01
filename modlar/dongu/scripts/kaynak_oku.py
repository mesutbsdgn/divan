#!/usr/bin/env python3
"""HTML/PDF research source reader and shared URL classification helpers."""
import argparse
import datetime as dt
import difflib
import email.utils
import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from urllib.parse import quote


def iso_date(value):
    if not value:
        return None
    value = str(value).strip()
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        try:
            return email.utils.parsedate_to_datetime(value).date().isoformat()
        except (TypeError, ValueError, OverflowError):
            match = re.search(r"\b(20\d{2})[-/](\d{1,2})[-/](\d{1,2})\b", value)
            if not match:
                return None
            try:
                return dt.date(*map(int, match.groups())).isoformat()
            except ValueError:
                return None


def _first_css(response, selectors):
    for selector, source in selectors:
        try:
            value = response.css(selector).get()
        except Exception:
            value = None
        if value and (parsed := iso_date(value)):
            return parsed, source
    return None, None


def extract_date(response):
    selectors = [
        ('meta[property="article:published_time"]::attr(content)', "article:published_time"),
        ('meta[property="article:modified_time"]::attr(content)', "article:modified_time"),
        ('meta[property="og:updated_time"]::attr(content)', "og:updated_time"),
        ('[itemprop="datePublished"]::attr(datetime)', "itemprop datePublished"),
        ('[itemprop="datePublished"]::attr(content)', "itemprop datePublished"),
        ('[itemprop="dateModified"]::attr(datetime)', "itemprop dateModified"),
        ('[itemprop="dateModified"]::attr(content)', "itemprop dateModified"),
    ]
    if (result := _first_css(response, selectors))[0]:
        return result

    def visit(obj):
        if isinstance(obj, dict):
            for key in ("datePublished", "dateModified"):
                if parsed := iso_date(obj.get(key)):
                    return parsed, f"JSON-LD {key}"
            for value in obj.values():
                found = visit(value)
                if found:
                    return found
        elif isinstance(obj, list):
            for value in obj:
                found = visit(value)
                if found:
                    return found
        return None

    try:
        blocks = response.css('script[type="application/ld+json"]::text').getall()
    except Exception:
        blocks = []
    for block in blocks:
        try:
            if found := visit(json.loads(block)):
                return found
        except (ValueError, TypeError):
            pass
    if (result := _first_css(response, [('time[datetime]::attr(datetime)', "time datetime")]))[0]:
        return result
    try:
        value = response.headers.get("Last-Modified") or response.headers.get("last-modified")
        if parsed := iso_date(value):
            return parsed, "last-modified"
    except Exception:
        pass
    return None, None


def classify(url, response=None, error=None):
    """Legacy-compatible classification shared with kaynak-dogrula.py."""
    if "..." in url or "\u2026" in url:
        return {"url": url, "durum": "olu", "http": None, "son_url": None, "baslik": None,
                "tarih": None, "tarih_kaynagi": None, "metin_uzunlugu": 0,
                "not": "kısaltılmış bağ (... içeriyor) — tam adres yazılmalı"}
    status = getattr(response, "status", None)
    final_url = getattr(response, "url", None)
    title, body = "", ""
    try:
        title = (response.css("title::text").get() or "").strip()
        body = response.get_all_text() or ""
    except Exception:
        pass
    excerpt = (title + " " + body[:500]).lower()
    challenge = any(term in excerpt for term in (
        "just a moment", "cloudflare", "checking your browser", "verify you are human",
        "captcha", "challenge-platform"))
    if error:
        if (isinstance(error, socket.gaierror) or "dns" in type(error).__name__.lower()
                or "name or service not known" in str(error).lower()
                or "nodename nor servname" in str(error).lower()):
            state, note = "dogrulanamadi", "DNS çözülemedi (coğrafi engel ya da olmayan alan adı)"
        else:
            state, note = "dogrulanamadi", f"istek başarısız: {type(error).__name__}"
    elif status in (404, 410):
        state, note = "olu", f"HTTP {status}"
    elif status in (401, 403, 429) or (status is not None and status >= 500) or challenge:
        state, note = "dogrulanamadi", f"HTTP {status}" if status else "challenge sayfası"
    elif status == 200 and re.search(r"page\s+not\s+found|\b404\b|sayfa\s+bulunamadı|not\s+found|doesn't\s+exist", excerpt, re.I):
        state, note = "yumusak404", "sayfa bulunamadı ifadesi"
    elif status is not None and 200 <= status < 400:
        state, note = "canli", ""
    else:
        state, note = "dogrulanamadi", f"HTTP {status}"
    date, date_source = extract_date(response) if response is not None else (None, None)
    return {"url": url, "durum": state, "http": status, "son_url": final_url,
            "baslik": title or None, "tarih": date, "tarih_kaynagi": date_source,
            "metin_uzunlugu": len(body), "not": note or None}


def _response_html(response):
    try:
        value = response.body
        if isinstance(value, bytes):
            return value.decode("utf-8", "replace")
    except Exception:
        pass
    try:
        return response.get().decode("utf-8", "replace")
    except Exception:
        return str(response)


# Ajan servisleri (OpenClaw gateway, launchd) dar PATH ile koşar; `which` yetmez (ölçüldü
# 29 Eyl 2026: gateway'de pdftotext bulunamadı, PDF "metin katmanı yok" diye döndü).
_ARAC_DIZINLERI = ("/opt/homebrew/bin", "/usr/local/bin", "/opt/miniconda3/bin", "/opt/local/bin")


def _arac(ad):
    env = os.environ.get("TUR_" + ad.upper())
    if env and os.access(env, os.X_OK):
        return env
    bulunan = shutil.which(ad)
    if bulunan:
        return bulunan
    for dizin in _ARAC_DIZINLERI:
        yol = os.path.join(dizin, ad)
        if os.access(yol, os.X_OK):
            return yol
    return None


def _pdfium_metin(data):
    """pdftotext yoksa saf Python yedeği (pypdfium2)."""
    try:
        import pypdfium2 as pdfium
        belge = pdfium.PdfDocument(data)
        return "\n".join(sayfa.get_textpage().get_text_range() for sayfa in belge).strip()
    except Exception:
        return ""


def _pdf_text(data):
    pdftotext = _arac("pdftotext")
    result = {"metin": "", "tarih": None, "tarih_kaynagi": None, "not": None}
    if not pdftotext:
        result["metin"] = _pdfium_metin(data)
        if len(result["metin"]) < 200:
            result["not"] = "PDF metin katmanı yok (taranmış olabilir)"
        return result
    with tempfile.NamedTemporaryFile(suffix=".pdf") as temp:
        temp.write(data)
        temp.flush()
        try:
            # -layout KULLANMA: iki sütunlu raporlarda sütunları aynı satıra dizer, cümlenin ortasına
            # komşu sütun girer ve alıntı kapısı gerçek alıntıyı reddeder (ölçüldü 29 Eyl 2026, JAPCC J36).
            proc = subprocess.run([pdftotext, "-enc", "UTF-8", temp.name, "-"],
                                  capture_output=True, text=True, timeout=30)
            if proc.returncode == 0:
                result["metin"] = proc.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            pass
        pdfinfo = _arac("pdfinfo")
        if pdfinfo:
            try:
                info = subprocess.run([pdfinfo, temp.name], capture_output=True, text=True, timeout=10)
                for key in ("CreationDate", "ModDate"):
                    match = re.search(rf"^{key}:\s*(.+)$", info.stdout, re.M)
                    if match:
                        raw = match.group(1).replace("D:", "")
                        found = (f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}" if re.match(r"^\d{8}", raw)
                                 else iso_date(raw))
                        if found:
                            result["tarih"], result["tarih_kaynagi"] = found, f"PDF {key}"
                            break
            except (OSError, subprocess.TimeoutExpired):
                pass
    if len(result["metin"]) < 200:
        result["not"] = "PDF metin katmanı yok (taranmış olabilir)"
    return result


def _read_response(url, response, kind, path, note=""):
    headers = getattr(response, "headers", {}) or {}
    ctype = (headers.get("Content-Type") or headers.get("content-type") or "").lower()
    body = getattr(response, "body", b"")
    is_pdf = "application/pdf" in ctype or (isinstance(body, bytes) and body.startswith(b"%PDF"))
    base = classify(url, response=response)
    if is_pdf:
        parsed = _pdf_text(body if isinstance(body, bytes) else bytes(body))
        title = base["baslik"]
        return {**base, "tur": "arsiv-pdf" if kind == "arsiv" else "pdf", "baslik": title,
                "tarih": parsed["tarih"] or base["tarih"],
                "tarih_kaynagi": parsed["tarih_kaynagi"] or base["tarih_kaynagi"],
                "metin": parsed["metin"], "metin_uzunlugu": len(parsed["metin"]), "yol": "pdftotext",
                "not": "; ".join(x for x in (note, parsed["not"], base["not"]) if x) or None}
    html = _response_html(response)
    import trafilatura
    try:
        text = trafilatura.extract(html, output_format="markdown", with_metadata=False,
                                  include_tables=True, favor_recall=True) or ""
    except Exception:
        text = ""
    page_date = None
    try:
        import htmldate
        page_date = iso_date(htmldate.find_date(html, original_date=True, extensive_search=False))
    except Exception:
        pass
    metadata = extract_date(response)
    return {**base, "tur": "arsiv-html" if kind == "arsiv" else "html",
            "tarih": page_date or metadata[0],
            "tarih_kaynagi": "htmldate" if page_date else metadata[1], "metin": text,
            "metin_uzunlugu": len(text), "yol": path,
            "not": "; ".join(x for x in (note, base["not"]) if x) or None}


_YEREL_IZIN = False  # yalnız _self_test açar; model ya da çağıran URL ile değiştiremez


def _adres_denetle(url):
    """SSRF koruması: yalnız http/https ve yalnız genel (public) IP'ye çözülen adresler okunur.
    Uygun değilse ValueError. Bağlantı IP'ye sabitlenmediği için DNS yeniden bağlama (rebinding)
    tam kapanmaz; tam koruma quoteproof/scripts/oku.py içindeki sabitlemeli okuyucudadır."""
    if _YEREL_IZIN:
        return
    import ipaddress
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("yalnız http/https desteklenir")
    host = parsed.hostname
    if not host:
        raise ValueError("geçersiz URL")
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80),
                                   proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError) as exc:
        raise ValueError(f"DNS çözülemedi: {host}") from exc
    if not infos:
        raise ValueError(f"adres bulunamadı: {host}")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if getattr(ip, "ipv4_mapped", None):
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise ValueError(f"yerel/özel ağ adresi engellendi ({host})")


def _fetch(url, timeout, dynamic=False, bekle=0):
    _adres_denetle(url)
    response = _fetch_ham(url, timeout, dynamic, bekle)
    son = getattr(response, "url", None)
    if son and son != url:
        _adres_denetle(son)  # yönlendirme yerel adrese gittiyse içerik atılır
    return response


def _fetch_ham(url, timeout, dynamic=False, bekle=0):
    if dynamic:
        from scrapling.fetchers import DynamicFetcher
        return DynamicFetcher.fetch(url, headless=True, network_idle=True, google_search=False,
                                    timeout=timeout * 1000, wait=bekle)
    from scrapling.fetchers import Fetcher
    return Fetcher.get(url, timeout=timeout, stealthy_headers=False)


def _wayback(url, timeout):
    from scrapling.fetchers import Fetcher
    api = "https://archive.org/wayback/available?url=" + quote(url, safe="")
    try:
        response = Fetcher.get(api, timeout=timeout, stealthy_headers=False)
        payload = json.loads(_response_html(response))
        snapshot = payload.get("archived_snapshots", {}).get("closest", {})
        return snapshot.get("url") if snapshot.get("available") else None, snapshot.get("timestamp")
    except Exception:
        return None, None


def oku(url, zaman_asimi=20, dinamik=True, arsiv=True):
    """Read a live HTML/PDF URL, optionally trying rendered HTML and Wayback."""
    result = {"url": url, "son_url": None, "tur": "html", "durum": "dogrulanamadi", "http": None,
              "baslik": None, "tarih": None, "tarih_kaynagi": None, "metin": "", "metin_uzunlugu": 0,
              "yol": "trafilatura", "not": None}
    if "..." in url or "\u2026" in url:
        base = classify(url)
        return {**result, **base, "tur": "html", "metin": "", "yol": "trafilatura"}
    try:
        response = _fetch(url, zaman_asimi)
        result = {**result, **_read_response(url, response, "canli", "trafilatura")}
        result["durum"] = classify(url, response=response)["durum"]
        if len(result["metin"]) < 200 and dinamik and result["durum"] == "canli":
            try:
                rendered = _fetch(url, zaman_asimi, dynamic=True)
                dynamic_result = _read_response(url, rendered, "canli", "scrapling-dinamik")
                if len(dynamic_result["metin"]) < 200:
                    # network_idle bazen içerik çizilmeden döner (ölçüldü: ASELSAN, 6 denemede 1);
                    # bir kez ek beklemeyle yeniden dene.
                    rendered = _fetch(url, zaman_asimi, dynamic=True, bekle=4000)
                    dynamic_result = _read_response(url, rendered, "canli", "scrapling-dinamik")
                if len(dynamic_result["metin"]) > len(result["metin"]):
                    result = {**result, **dynamic_result}
            except Exception as exc:
                result["not"] = "; ".join(x for x in (result.get("not"), f"dinamik okuma başarısız: {type(exc).__name__}") if x)
    except Exception as exc:
        result = {**result, **classify(url, error=exc)}
    if result["durum"] in ("olu", "dogrulanamadi") and arsiv:
        snapshot, timestamp = _wayback(url, zaman_asimi)
        if snapshot:
            try:
                response = _fetch(snapshot, zaman_asimi)
                prev = result["durum"]
                archived = _read_response(snapshot, response, "arsiv", "wayback")
                result = {**result, **archived, "url": url, "son_url": archived.get("son_url"),
                          "tur": archived["tur"], "durum": "canli", "yol": "wayback",
                          "not": f"Wayback anlık görüntüsü {timestamp}; özgün: {prev}"}
            except Exception:
                pass
    result["metin"] = (result.get("metin") or "")[:200000]
    result["metin_uzunlugu"] = len(result["metin"])
    return result


def normalize_quote(value):
    value = unicodedata.normalize("NFKC", value).lower().replace("-\n", "")
    value = re.sub(r"[\u2010-\u2015\u2212\ufe58\ufe63\uff0d]", "-", value)
    value = re.sub(r"[\"'`´‘’‚‛“”„‟＇]", "'", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def belge_ici_ara(metin, sorgu, baglam=500, azami_isabet=8):
    """Uzun belgede yalnız sorgunun geçtiği yerlerin çevresini döndür (token tasarrufu).

    Ölçüldü 29 Eyl 2026: PDF'ler tam okununca araştırma koşusunun girdisi 121k → 251k token.
    `sorgu` içinde '|' ile birden çok terim; büyük/küçük harf ve boşluk/satır sonu farkı yok
    sayılır. Dönüş: (metin, isabet_sayisi).
    """
    terimler = [t.strip() for t in (sorgu or "").split("|") if t.strip()]
    if not terimler or not metin:
        return "", 0
    desen = re.compile("|".join(r"\s+".join(map(re.escape, t.split())) for t in terimler), re.I)
    konumlar = [(m.start(), m.end()) for m in desen.finditer(metin)]
    if not konumlar:
        return "", 0
    pencereler = []
    for bas, son in konumlar:
        bas, son = max(0, bas - baglam), min(len(metin), son + baglam)
        if pencereler and bas <= pencereler[-1][1]:
            pencereler[-1][1] = max(pencereler[-1][1], son)
        else:
            pencereler.append([bas, son])
    parcalar = []
    for i, (bas, son) in enumerate(pencereler[:azami_isabet], 1):
        yuzde = round(100 * bas / max(1, len(metin)))
        parcalar.append(f"[isabet {i}/{len(pencereler)} · belgenin ~%{yuzde}'i]\n"
                        + ("…" if bas else "") + metin[bas:son].strip() + ("…" if son < len(metin) else ""))
    if len(pencereler) > azami_isabet:
        parcalar.append(f"[{len(pencereler) - azami_isabet} isabet daha var; sorguyu daralt]")
    return "\n\n".join(parcalar), len(konumlar)


def quote_match(quote_text, page_text):
    """Return (match kind, percent); comparison stays bounded for long pages."""
    needle, haystack = normalize_quote(quote_text), normalize_quote(page_text)
    if not needle:
        return "yok", 0
    if needle in haystack:
        return "tam", 100
    windows = [haystack]
    if len(haystack) > 12000:
        words = needle.split()
        anchor = " ".join(words[:6])
        starts, pos = [], 0
        while anchor and (pos := haystack.find(anchor, pos)) >= 0:
            starts.append(pos)
            pos += max(1, len(anchor))
            if len(starts) >= 128:
                break
        if not starts:
            return "yok", 0
        windows = [haystack[max(0, start - 2000):start + len(anchor) + 2000] for start in starts]
    best, best_window = 0, ""
    for window in windows:
        block = difflib.SequenceMatcher(None, needle, window, autojunk=False).find_longest_match(
            0, len(needle), 0, len(window))
        if block.size > best:
            best, best_window = block.size, window
    percent = round(100 * best / len(needle))
    if best / len(needle) < 0.8:
        return "yok", percent
    # Yakın eşleşme yazım farkını affeder, SAYIYI affetmez: kapının asıl işi "%6" yerine
    # "%16" yazılan iddiayı yakalamak. Alıntıdaki her sayı eşleşen pencerede birebir geçmeli.
    sayilar = set(re.findall(r"\d+(?:[.,]\d+)*", needle))
    pencere_sayilari = set(re.findall(r"\d+(?:[.,]\d+)*", best_window))
    if sayilar - pencere_sayilari:
        return "yok", percent
    return "yakin", percent


def _quote_self_test():
    tests = [
        ("tam", quote_match("A short exact citation is here", "Intro. A short exact citation is here. End.")[0]),
        ("tam", quote_match("‘A long—dash’", '“A long-dash”')[0]),
        ("yakin", quote_match("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu", "alpha beta gamma delta epsilon zeta eta theta iota kappa lambdX unrelated")[0]),
        ("yok", quote_match("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu", "unrelated page content only")[0]),
    ]
    tests.append(("yok", quote_match("the fleet lost exactly 45 aircraft during the long winter campaign of that year",
                                     "Intro. the fleet lost exactly 46 aircraft during the long winter campaign of that year. End.")[0]))
    ornek = "Giriş. " + "dolgu metni " * 300 + "By August 2023, just 6% of\nExcalibur rounds landed on target. " + "dolgu " * 300 + "Excalibur again."
    parca, adet = belge_ici_ara(ornek, "6% of excalibur|excalibur again", baglam=40)
    tests.append(("ara", "ara" if adet == 2 and "landed on target" in parca and len(parca) < 400 else f"ara? {adet} {len(parca)}"))
    tests.append(("ara-yok", "ara-yok" if belge_ici_ara(ornek, "olmayan terim")[1] == 0 else "?"))
    large_page = "prefix " + "x " * 99000 + "one two three four five six seven"
    started = time.perf_counter()
    large_kind = quote_match("one two three four five six seven", large_page)[0]
    elapsed = time.perf_counter() - started
    tests.append(("tam", large_kind if elapsed < 1 else f"{large_kind} ({elapsed:.3f}s)"))
    for expected, actual in tests:
        print(f"{'PASS' if expected == actual else 'FAIL'} quote {expected}: {actual}")
    return all(a == b for a, b in tests)


def _self_test():
    global _YEREL_IZIN
    _YEREL_IZIN = True  # sınama sunucusu 127.0.0.1'de
    pages = {
        "/article": (200, '<html><head><title>Article</title><meta property="article:published_time" content="2025-03-04"></head><body><article><h1>Makale</h1><p>' + ("Makale metni ve yayın tarihi. " * 15) + "</p></article></body></html>", "text/html"),
        "/pdf": (200, _minimal_pdf(), "application/pdf"),
        "/missing": (404, "gone", "text/plain"),
    }
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            status, body, ctype = pages[self.path]
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(body if isinstance(body, bytes) else body.encode())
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
    results = [oku(base + "/article", arsiv=False), oku(base + "/pdf", dinamik=False, arsiv=False),
               oku(base + "/missing", arsiv=False), oku("https://example.org/...")]
    checks = [
        ("HTML makale", results[0]["durum"] == "canli" and len(results[0]["metin"]) >= 200 and results[0]["tarih"] == "2025-03-04"),
        ("PDF metni", results[1]["durum"] == "canli" and "Merhaba PDF" in results[1]["metin"]),
        ("404", results[2]["durum"] == "olu"),
        ("kısaltılmış bağ", results[3]["durum"] == "olu" and results[3]["http"] is None),
    ]
    for label, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {label}")
    server.shutdown()
    server.server_close()
    quotes_ok = _quote_self_test()
    return 0 if all(ok for _, ok in checks) and quotes_ok else 1


def _minimal_pdf():
    content = b"BT /F1 18 Tf 72 720 Td (Merhaba PDF) Tj ET"
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream"]
    data = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(data)
    data.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        data.extend(f"{offset:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--azami-karakter", type=int, default=200000)
    parser.add_argument("--arsivsiz", action="store_true")
    parser.add_argument("--dinamiksiz", action="store_true")
    parser.add_argument("--ara", default="", help="belge içi arama: yalnız isabet çevrelerini bas ('|' ile çok terim)")
    parser.add_argument("--baglam", type=int, default=500)
    parser.add_argument("--sina", action="store_true")
    parser.add_argument("--alinti-denetle", action="store_true")
    args = parser.parse_args()
    if args.sina:
        return _self_test()
    if args.alinti_denetle:
        jobs = json.load(sys.stdin)
        out = []
        for job in jobs:
            page = oku(job["url"], arsiv=True)
            matched = [quote_match(q, page["metin"]) for q in job.get("alintilar", [])]
            out.append({"faz": job.get("faz"), "url": job["url"], "durum": page["durum"],
                        "not": page["not"], "metin_uzunlugu": page["metin_uzunlugu"], "eslesmeler": matched})
        print(json.dumps(out, ensure_ascii=False))
        return 0
    if not args.url:
        parser.error("URL gerekli")
    result = oku(args.url, dinamik=not args.dinamiksiz, arsiv=not args.arsivsiz)
    if args.ara:
        parca, adet = belge_ici_ara(result["metin"], args.ara, args.baglam)
        result["isabet"] = adet
        result["metin"] = parca or f"[ara: '{args.ara}' için isabet yok]"
    result["metin"] = result["metin"][:max(0, args.azami_karakter)]
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        for key in ("url", "tur", "durum", "tarih", "yol"):
            print(f"# {key}: {result.get(key) or '—'}")
        print(result["metin"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
