import urllib.request
from bs4 import BeautifulSoup

UA = {"User-Agent": "HealthGraphBuilder/1.0 (research)"}
html = urllib.request.urlopen(urllib.request.Request("https://medlineplus.gov/diabetes.html", headers=UA), timeout=90).read().decode("utf-8", "ignore")
soup = BeautifulSoup(html, "lxml")
summary = soup.select_one("#topic-summary")
print("summary tag", summary.name if summary else None)
if summary:
    for child in summary.find_all(recursive=False)[:12]:
        print("CHILD", child.name, child.get("id"), child.get("class"), child.get_text(" ", strip=True)[:100])
    h = summary.find(lambda t: t.name in ("h2", "h3", "h4") and "symptoms" in t.get_text().lower())
    print("HEAD", h)
    if h:
        par = h.parent
        print("PARENT", par.name, par.get("class"), par.get("id"))
        print(str(par)[:3000].replace("\n", " "))
