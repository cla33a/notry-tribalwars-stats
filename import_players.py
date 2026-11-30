import json, re, urllib.request
from pathlib import Path
from bs4 import BeautifulSoup

path = Path("player-results.json")
data = json.loads(path.read_text())
def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table.ranking-table")
    if not table:
        raise ValueError("Ranking unavailable")
    players = []
    for row in table.select("tr"):
        cells = [c.get_text(strip=True) for c in row.find_all("td")]
        if len(cells) != 5:
            continue
        rank, name, tribe, points, villages = cells
        players.append(dict(rank=int(rank), player=name, tribe=tribe, gamePoints=int(re.sub(r"[^0-9]", "", points)), villages=int(villages)))
    if not players:
        raise ValueError("Empty ranking")
    return players

# Refresh only known rounds; never guess completion dates or round IDs.
for r in data["rounds"]:
    try:
        req = urllib.request.Request(r["source"], headers={"User-Agent":"NoTry public ranking tracker"})
        with urllib.request.urlopen(req, timeout=20) as response:
            r["players"] = parse(response.read())
    except Exception as exc:
        print("Retaining cached round", r["round"], str(exc))
path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n")
