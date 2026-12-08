import json
import urllib.parse
import urllib.request

UA = {"User-Agent": "HealthGraphBuilder/1.0 (research; contact: local)"}


def get(url, timeout=90):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode("utf-8", "ignore")


def api(params):
    return json.loads(get("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(params)))


print("== properties ==")
for term in ["anatomical location", "complication", "has part", "location", "medical condition", "active ingredient", "route of administration"]:
    data = api({"action": "wbsearchentities", "search": term, "language": "en", "type": "property", "format": "json", "limit": 5})
    print(term, [(x["id"], x["label"]) for x in data["search"]])

print("\n== classes ==")
for term in ["symptom", "anatomical structure", "organ", "organ system", "medication", "medical test", "virus", "bacteria", "fungus", "risk factor", "therapy", "prevention", "medical condition", "microorganism"]:
    data = api({"action": "wbsearchentities", "search": term, "language": "en", "type": "item", "format": "json", "limit": 4})
    print(term, [(x["id"], x["label"], x.get("description")) for x in data["search"]])
