import json
import re
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup

UA = {"User-Agent": "HealthGraphBuilder/1.0 (research; contact: local)"}


def get(url, timeout=90):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf-8", "ignore")


def sparql(query):
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": query, "format": "json"})
    return json.loads(get(url, 150))


print("== Wikidata simple query ==")
q = 'SELECT ?item ?itemLabel WHERE { ?item wdt:P31 wd:Q12136 . SERVICE wikibase:label { bd:serviceParam wikibase:language "id,en" . } } LIMIT 8'
try:
    for row in sparql(q)["results"]["bindings"]:
        print(row["item"]["value"].split("/")[-1], row["itemLabel"]["value"])
except Exception as exc:
    print("ERR", exc)

print("\n== Property discovery ==")
for term in ["has cause", "risk factor", "contraindication", "diagnostic method", "treatment", "prevention", "complication"]:
    try:
        u = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({
            "action": "wbsearchentities", "search": term, "language": "en", "type": "property",
            "format": "json", "limit": 4,
        })
        data = json.loads(get(u))
        print(term, [(x["id"], x["label"], x.get("description")) for x in data["search"]])
    except Exception as exc:
        print(term, "ERR", exc)

print("\n== MedlinePlus href sample ==")
html = get("https://medlineplus.gov/healthtopics.html")
hrefs = re.findall(r'href=["\']([^"\']+)["\']', html)
uniq = list(dict.fromkeys(hrefs))
print("total hrefs", len(uniq))
print([h for h in uniq if re.match(r"^/?[a-z0-9-]+\.html$", h)][:60])
soup = BeautifulSoup(html, "lxml")
print("topic links sample", [(a.get_text(" ", strip=True), a.get("href")) for a in soup.select("a[href$='.html']")[:25]])
