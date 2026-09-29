#!/usr/bin/env python3
"""Search keyless scholarly metadata APIs and normalize results."""
import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


_KAYNAKLAR = ("openalex", "crossref", "pubmed", "arxiv", "europepmc")
_UA = "tur-arastir/1.0"


def _istek(url, zaman_asimi=15, accept="application/json"):
    request = urllib.request.Request(url, headers={"User-Agent": _UA, "Accept": accept})
    with urllib.request.urlopen(request, timeout=zaman_asimi) as response:
        return response.read()


def _json(url, zaman_asimi=15):
    return json.loads(_istek(url, zaman_asimi).decode("utf-8"))


def _yazarlar(values):
    names = []
    for value in values or []:
        if isinstance(value, str):
            name = value.strip()
        elif isinstance(value, dict):
            author = value.get("author") if isinstance(value.get("author"), dict) else value
            name = str(author.get("display_name") or author.get("name") or "").strip()
        else:
            name = ""
        if name:
            names.append(name)
    return names[:3] + (["vd."] if len(names) > 3 else [])


def _turu_esle(value, default="?"):
    value = str(value or "").lower()
    if any(word in value for word in ("preprint", "posted-content", "preprint")):
        return "onbaski"
    if any(word in value for word in ("article", "journal", "peer", "research-article")):
        return "hakemli"
    return default


def _doi_bare(doi):
    doi = str(doi or "").strip()
    if doi.lower().startswith("https://doi.org/"):
        doi = doi[len("https://doi.org/"):]
    elif doi.lower().startswith("http://doi.org/"):
        doi = doi[len("http://doi.org/"):]
    elif doi.lower().startswith("doi:"):
        doi = doi[4:].strip()
    return doi


def _doi_url(doi, url):
    return ("https://doi.org/" + _doi_bare(doi)) if doi else (url or "")


def _ozet(metin):
    return str(metin or "").strip()[:300]


def _ters_ozet(index):
    if not isinstance(index, dict):
        return ""
    words = []
    for word, positions in index.items():
        for position in positions or []:
            if isinstance(position, int) and position >= 0:
                words.append((position, word))
    words.sort()
    return _ozet(" ".join(word for _, word in words))


def _sonuc(kaynak, baslik="", yil=None, yazarlar=None, venue="", tur="?", doi="", url="", ozet=""):
    return {"kaynak": kaynak, "baslik": str(baslik or "").strip(), "yil": yil,
            "yazarlar": _yazarlar(yazarlar), "venue": str(venue or "").strip(),
            "tur": tur if tur in ("hakemli", "onbaski", "?") else "?",
            "doi": _doi_bare(doi), "url": _doi_url(doi, url), "ozet": _ozet(ozet)}


def _openalex(q, n, timeout):
    params = urllib.parse.urlencode({"search": q, "per_page": n, "mailto": "tur-arastir@example.com"})
    data = _json("https://api.openalex.org/works?" + params, timeout)
    out = []
    for item in data.get("results", []):
        location = item.get("primary_location") or {}
        source = location.get("source") or {}
        typ = item.get("type") or ""
        authors = [a.get("author", {}).get("display_name", "") for a in item.get("authorships", [])]
        out.append(_sonuc("openalex", item.get("display_name"), item.get("publication_year"), authors,
                          source.get("display_name"), _turu_esle(typ), item.get("doi"),
                          item.get("doi") or item.get("id"), _ters_ozet(item.get("abstract_inverted_index"))))
    return out


def _crossref(q, n, timeout):
    params = urllib.parse.urlencode({"query": q, "rows": n})
    data = _json("https://api.crossref.org/works?" + params, timeout)
    out = []
    for item in data.get("message", {}).get("items", []):
        parts = (item.get("issued") or {}).get("date-parts") or [[]]
        authors = [" ".join(x for x in (a.get("given"), a.get("family")) if x) for a in item.get("author", [])]
        titles, venues = item.get("title") or [], item.get("container-title") or []
        out.append(_sonuc("crossref", titles[0] if titles else "", parts[0][0] if parts[0] else None,
                          authors, venues[0] if venues else "", _turu_esle(item.get("type")),
                          item.get("DOI"), item.get("URL")))
    return out


def _pubmed(q, n, timeout):
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    search = urllib.parse.urlencode({"db": "pubmed", "retmode": "json", "retmax": n, "term": q})
    ids = _json(base + "esearch.fcgi?" + search, timeout).get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []
    summary = urllib.parse.urlencode({"db": "pubmed", "retmode": "json", "id": ",".join(ids)})
    data = _json(base + "esummary.fcgi?" + summary, timeout).get("result", {})
    out = []
    for pmid in ids:
        item = data.get(pmid) or {}
        pubdate = str(item.get("pubdate") or "")
        year = pubdate[:4] if pubdate[:4].isdigit() else None
        doi = next((a.get("value", "") for a in item.get("articleids", [])
                    if a.get("idtype") == "doi"), "")
        authors = [a.get("name", "") for a in item.get("authors", [])]
        out.append(_sonuc("pubmed", item.get("title"), year, authors, item.get("fulljournalname"),
                          "hakemli", doi, "https://pubmed.ncbi.nlm.nih.gov/" + str(pmid) + "/"))
    return out


def _arxiv(q, n, timeout):
    params = urllib.parse.urlencode({"search_query": "all:" + q, "max_results": n})
    root = ET.fromstring(_istek("http://export.arxiv.org/api/query?" + params, timeout,
                                "application/atom+xml").decode("utf-8"))
    ns = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    out = []
    for entry in root.findall("a:entry", ns):
        published = entry.findtext("a:published", default="", namespaces=ns)
        doi = entry.findtext("arxiv:doi", default="", namespaces=ns)
        authors = [a.findtext("a:name", default="", namespaces=ns) for a in entry.findall("a:author", ns)]
        out.append(_sonuc("arxiv", entry.findtext("a:title", default="", namespaces=ns),
                          published[:4] if published[:4].isdigit() else None, authors, "arXiv", "onbaski",
                          doi, entry.findtext("a:id", default="", namespaces=ns),
                          entry.findtext("a:summary", default="", namespaces=ns)))
    return out


def _europepmc(q, n, timeout):
    params = urllib.parse.urlencode({"query": q, "format": "json", "pageSize": n})
    data = _json("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + params, timeout)
    out = []
    for item in data.get("resultList", {}).get("result", []):
        doi = item.get("doi") or ""
        urls = item.get("fullTextUrlList", {}).get("fullTextUrl", [])
        url = next((x.get("url") for x in urls if x.get("url")), "")
        preprint = str(item.get("isPreprint", "")).lower() == "true" or item.get("source") in ("PPR", "PRE")
        author_string = item.get("authorString") or ""
        authors = [x.strip() for x in author_string.split(",") if x.strip()]
        out.append(_sonuc("europepmc", item.get("title"), item.get("pubYear"), authors,
                          item.get("journalTitle") or item.get("source"),
                          "onbaski" if preprint else "hakemli", doi, url, item.get("abstractText")))
    return out


_ARAMALAR = {"openalex": _openalex, "crossref": _crossref, "pubmed": _pubmed,
             "arxiv": _arxiv, "europepmc": _europepmc}


def ara(sorgu, kaynaklar=("openalex", "crossref", "arxiv"), adet=5, zaman_asimi=15):
    """Search scholarly indexes; failures skip only the affected source."""
    if isinstance(kaynaklar, str):
        kaynaklar = tuple(x.strip() for x in kaynaklar.split(",") if x.strip())
    unknown = [name for name in kaynaklar if name not in _ARAMALAR]
    if unknown:
        raise ValueError("Bilinmeyen kaynak: " + ", ".join(unknown))
    results = []
    for name in kaynaklar:
        try:
            results.extend(_ARAMALAR[name](str(sorgu), max(1, int(adet)), zaman_asimi))
        except Exception as exc:
            print(f"uyarı: {name} atlandı ({type(exc).__name__})", file=sys.stderr)
    return results


def _format(result):
    authors = ", ".join(result["yazarlar"]) or "yazar bilinmiyor"
    return f"[{result['kaynak']}] {result['yil'] or 'Yıl yok'} · {result['tur']} · {result['baslik']} — {authors} · {result['url']}"


def _sina():
    import io
    from unittest.mock import patch

    passed = failed = 0

    def check(name, condition):
        nonlocal passed, failed
        if condition:
            passed += 1
            print("PASS " + name)
        else:
            failed += 1
            print("FAIL " + name)

    class Reply:
        def __init__(self, data): self.data = data
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self): return self.data

    openalex_data = {"results": [{"display_name": "Scholarly finding", "publication_year": 2024,
        "doi": "10.1234/example", "type": "article", "authorships": [
            {"author": {"display_name": "A One"}}, {"author": {"display_name": "B Two"}},
            {"author": {"display_name": "C Three"}}, {"author": {"display_name": "D Four"}}],
        "abstract_inverted_index": {"abstract": [0], "reconstructed": [1], "correctly.": [2]}}]}
    with patch("urllib.request.urlopen", return_value=Reply(json.dumps(openalex_data).encode())):
        item = _openalex("test", 3, 1)[0]
    check("OpenAlex başlık/yıl/yazar/abstract", item["baslik"] == "Scholarly finding" and item["yil"] == 2024
          and item["yazarlar"] == ["A One", "B Two", "C Three", "vd."]
          and item["ozet"] == "abstract reconstructed correctly.")

    atom = b'''<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>https://arxiv.org/abs/1234.5678</id><title>Atom title</title><published>2023-02-01T00:00:00Z</published><author><name>A Author</name></author></entry></feed>'''
    with patch("urllib.request.urlopen", return_value=Reply(atom)):
        item = _arxiv("test", 1, 1)[0]
    check("arXiv Atom başlık/yıl/url", item["baslik"] == "Atom title" and item["yil"] == "2023"
          and item["url"] == "https://arxiv.org/abs/1234.5678")

    esearch = json.dumps({"esearchresult": {"idlist": ["42"]}}).encode()
    esummary = json.dumps({"result": {"42": {"title": "PubMed title", "pubdate": "2022 Jan",
        "articleids": [{"idtype": "doi", "value": "10.5555/pubmed"}], "authors": [{"name": "P Author"}],
        "fulljournalname": "Journal"}}}).encode()
    seen = []
    def pubmed_reply(request, timeout):
        seen.append(request.full_url)
        return Reply(esearch if "esearch.fcgi" in request.full_url else esummary)
    with patch("urllib.request.urlopen", side_effect=pubmed_reply):
        item = _pubmed("test", 1, 1)[0]
    check("PubMed esearch → esummary id akışı", len(seen) == 2 and "esummary.fcgi" in seen[1]
          and "id=42" in seen[1] and item["yil"] == "2022" and item["url"] == "https://doi.org/10.5555/pubmed")

    check("DOI URL canonicalization", _sonuc("test", doi="10.1000/xyz", url="https://example.org")["url"]
          == "https://doi.org/10.1000/xyz")

    original = _ARAMALAR["openalex"]
    def fail(*args): raise OSError("offline")
    try:
        _ARAMALAR["openalex"] = fail
        def crossref_reply(request, timeout):
            if "crossref.org" in request.full_url:
                return Reply(json.dumps({"message": {"items": [{"title": ["Crossref title"],
                    "type": "journal-article", "author": [{"given": "C", "family": "Author"}] }]}}).encode())
            return Reply(json.dumps(openalex_data).encode())
        with patch("urllib.request.urlopen", side_effect=crossref_reply), patch("sys.stderr", new_callable=io.StringIO):
            remaining = ara("test", ("openalex", "crossref"), 1, 1)
    finally:
        _ARAMALAR["openalex"] = original
    check("kaynak hatasında diğer kaynaklar sürer", len(remaining) == 1 and remaining[0]["kaynak"] == "crossref")

    print(f"Sonuç: {passed} PASS · {failed} FAIL")
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Anahtarsız akademik kaynak arama")
    parser.add_argument("sorgu", nargs="?")
    parser.add_argument("--kaynak", default="openalex,crossref,arxiv")
    parser.add_argument("--adet", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--sina", action="store_true")
    args = parser.parse_args(argv)
    if args.sina:
        return _sina()
    if not args.sorgu:
        parser.error("sorgu zorunlu ( --sina dışında )")
    results = ara(args.sorgu, args.kaynak, args.adet)
    if args.json:
        print(json.dumps({"sorgu": args.sorgu, "sonuclar": results}, ensure_ascii=False))
    else:
        for result in results:
            print(_format(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
