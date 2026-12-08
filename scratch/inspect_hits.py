from src.collectors import wikidata
from src.utils.text import Translator

for term in ["coronary artery disease", "myocardial infarction", "asthma", "Mycobacterium tuberculosis", "metformin"]:
    hits = wikidata.search(term, limit=8)
    print("\n", term)
    for h in hits:
        print(" ", h["id"], repr(h.get("label")), repr(h.get("description", ""))[:110])
