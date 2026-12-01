"""Fetch REAL passages from reliable sources. Nothing here fabricates content or citations.

* MedlinePlus (U.S. National Library of Medicine) Health Topics web service: free, no API key.
  https://wsearch.nlm.nih.gov/ws/query?db=healthTopics&term=...   (MedlinePlus content is public domain unless marked otherwise)
* Generic page ingest (`python -m rag.ingest --url ...`) for NHS (nhs.uk) / WHO (who.int) pages you are licensed to use.
  NHS content: Open Government Licence-style terms via NHS website content API terms; WHO: CC BY-NC-SA 3.0 IGO for most pages.
  Check the licence of each page before redistributing. Pages are stored locally with their original URL and publisher."""
import hashlib, html, json, os, re, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser

MEDLINE_URL = "https://wsearch.nlm.nih.gov/ws/query"
PUBLISHERS = {"medlineplus.gov": ("MedlinePlus, U.S. National Library of Medicine", "Public domain (U.S. government work) unless otherwise marked"),
              "nhs.uk": ("NHS (National Health Service, UK)", "NHS website content licence / Open Government Licence terms; check page footer"),
              "who.int": ("World Health Organization (WHO)", "CC BY-NC-SA 3.0 IGO unless otherwise stated")}
UA = {"User-Agent": "HealthTrackAI-educational/2.0 (+local)"}

def _get(url, timeout=6):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def strip_html(s):
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?i)</?(p|br|li|div|h\d|ul|ol)[^>]*>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"[ \t]+", " ", html.unescape(s)).strip()

def chunk(text, max_chars=650, max_chunks=4):
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n|\n", text) if len(p.strip()) > 40]
    out, cur = [], ""
    for p in paras:
        if len(cur) + len(p) + 1 <= max_chars: cur = (cur + " " + p).strip()
        else:
            if cur: out.append(cur)
            cur = p[:max_chars * 2] if len(p) > max_chars * 2 else p
    if cur: out.append(cur)
    return out[:max_chunks]

def _pid(url, text): return hashlib.sha1((url + text[:80]).encode()).hexdigest()[:16]

def publisher_for(url):
    host = urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")
    for dom, (pub, lic) in PUBLISHERS.items():
        if host == dom or host.endswith("." + dom): return pub, lic
    return None, None

def parse_medlineplus(xml_text, topic):
    """Parse MedlinePlus web-service XML into passage dicts."""
    root = ET.fromstring(xml_text); now = datetime.now(timezone.utc).isoformat(timespec="seconds"); out = []
    for doc in root.iter("document"):
        url = doc.attrib.get("url", "")
        if not publisher_for(url)[0]: continue                       # only accept known publisher domains
        c = {}
        for el in doc.findall("content"): c.setdefault(el.attrib.get("name"), []).append("".join(el.itertext()))
        title = strip_html(" ".join(c.get("title", [""]))); alt = [strip_html(a) for a in c.get("altTitle", [])]
        summary = " ".join(c.get("FullSummary", []) or c.get("snippet", []))
        body = strip_html(html.unescape(summary))
        if not title or not body: continue
        for ch in chunk(body):
            out.append(dict(id=_pid(url, ch), topic=topic, title=title, alt_titles=alt, publisher=publisher_for(url)[0], licence=publisher_for(url)[1],
                            url=url, text=ch, retrieved_at=now, source="medlineplus-web-service"))
    return out

def fetch_medlineplus(term, retmax=3, timeout=6):
    q = urllib.parse.urlencode({"db": "healthTopics", "term": term, "retmax": retmax, "rettype": "all"})
    return parse_medlineplus(_get(f"{MEDLINE_URL}?{q}", timeout), term)

class _Text(HTMLParser):
    def __init__(self): super().__init__(); self.title = ""; self._t = False; self.parts = []; self._skip = 0
    def handle_starttag(self, tag, a):
        if tag == "title": self._t = True
        if tag in ("script", "style", "nav", "footer", "header", "form"): self._skip += 1
        if tag in ("p", "li", "h1", "h2", "h3", "br"): self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag == "title": self._t = False
        if tag in ("script", "style", "nav", "footer", "header", "form") and self._skip: self._skip -= 1
    def handle_data(self, d):
        if self._t: self.title += d
        elif not self._skip: self.parts.append(d)

def fetch_page(url, topic, timeout=10):
    """Ingest one page from an allow-listed publisher (NHS / WHO / MedlinePlus). Raises ValueError for other domains."""
    pub, lic = publisher_for(url)
    if not pub: raise ValueError("Only medlineplus.gov, nhs.uk and who.int pages are accepted")
    p = _Text(); p.feed(_get(url, timeout))
    title = re.sub(r"\s+", " ", html.unescape(p.title)).strip(); body = "".join(p.parts)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return [dict(id=_pid(url, c), topic=topic, title=title or url, alt_titles=[], publisher=pub, licence=lic, url=url, text=c, retrieved_at=now, source="page-ingest")
            for c in chunk(body, max_chunks=6)]
