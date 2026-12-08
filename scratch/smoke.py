from src.collectors import wikidata, medlineplus, rxnorm
from src.collectors.seed import DISEASE_SEEDS
from src.utils.text import Translator

t = Translator()
print("translate:", t.translate("shortness of breath"))
e = wikidata.resolve(DISEASE_SEEDS[0][0], translator=t, prefer="disease")
print("entity:", e["id"] if e else None)
if e:
    print("label:", wikidata.label(e, t))
    print("desc:", wikidata.description(e, t)[:120])
    print("P780:", wikidata.values(e, "P780")[:3])
    print("ref:", wikidata.reference(wikidata.claims(e, "P780")[0], e["id"]) if wikidata.claims(e, "P780") else "-")
print("rxnorm:", rxnorm.resolve_ingredient("metformin"))
print("topics:", len(medlineplus.topic_index()))
