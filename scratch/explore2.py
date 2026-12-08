import json
import re
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup

UA = {"User-Agent": "HealthGraphBuilder/1.0 (research; contact: local)"}


def get(url, timeout=90):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf-8", "ignore")


print("== MedlinePlus A-Z page ==")
html = get("https://medlineplus.gov/healthtopics_a.html")
soup = BeautifulSoup(html, "lxml")
links = [(a.get_text(" ", strip=True), a.get("href")) for a in soup.select("a[href]")]
topics = [x for x in links if x[1] and re.match(r"https://medlineplus\.gov/[a-z0-9-]+\.html", x[1])]
print("topics", len(topics))
print(topics[:20])

print("\n== Topic page structure ==")
page = get("https://medlineplus.gov/diabetes.html")
s2 = BeautifulSoup(page, "lxml")
for sel in ["main", "article", "#topic-summary", ".main-content", "section"]:
    nodes = s2.select(sel)
    print(sel, len(nodes), [len(n.get_text(" ", strip=True)) for n in nodes[:5]])
heads = [h.get_text(" ", strip=True) for h in s2.select("h2, h3")]
print("headings", heads[:30])

print("\n== RxNorm brand names ==")
for url in [
    "https://rxnav.nlm.nih.gov/REST/brandNames.json?ingredient=metformin",
    "https://rxnav.nlm.nih.gov/REST/rxcui/6809/related.json?tty=BN",
]:
    try:
        print(url, get(url)[:800])
    except Exception as exc:
        print(url, "ERR", exc)

print("\n== Wikidata item sample claims ==")
u = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({
    "action": "wbgetentities", "ids": "Q12206", "props": "labels|descriptions|claims",
    "languages": "id|en", "format": "json",
})
data = json.loads(get(u))["entities"]["Q12206"]
print("label id", data["labels"].get("id"), "desc id", data["descriptions"].get("id"))
print("props", sorted(data["claims"].keys())[:80])
for p in ["P780", "P828", "P5642", "P923", "P924", "P2176", "P279"]:
    if p in data["claims"]:
        vals = [c["mainsnak"]["datavalue"]["value"]["id"] for c in data["claims"][p][:4] if "datavalue" in c["mainsnak"]]
        refs = []
        for c in data["claims"][p][:2]:
            refs.append(c.get("references", [])[:1])
        print(p, vals, "refs", json.dumps(refs, ensure_ascii=False)[:500])
