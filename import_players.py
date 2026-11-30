import json, re, urllib.request, time
from urllib.parse import urljoin, urlsplit
from datetime import datetime, timezone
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

DOMAINS = dict(RO="triburile.ro", US="tribalwars.us", UK="tribalwars.co.uk", DE="die-staemme.de", PL="plemiona.pl", BR="tribalwars.com.br", FR="guerretribale.fr", NL="tribalwars.nl", PT="tribalwars.com.pt", ES="guerrastribales.es", CZ="divokekmeny.cz", INT="tribalwars.net")
def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent":"NoTry public ranking tracker"})
    with urllib.request.urlopen(req, timeout=20) as response:
        return response.read()
def all_players(url):
    pending, visited, players = [url], set(), {}
    while pending:
        page = pending.pop(0)
        if page in visited:
            continue
        if len(visited) >= 500:
            raise ValueError("Pagination safety limit")
        visited.add(page)
        html = fetch(page)
        for p in parse(html):
            players[p["player"]] = p
        soup = BeautifulSoup(html, "html.parser")
        for a in soup.select("a[href]"):
            target = urljoin(page, a["href"])
            u, base = urlsplit(target), urlsplit(url)
            if u.netloc == base.netloc and u.path.rstrip("/") == base.path.rstrip("/") and u.query and target not in visited and target not in pending:
                pending.append(target)
        time.sleep(0.5)
    return sorted(players.values(), key=lambda p:p["rank"])

known = {(r["community"], str(r["round"])):r for r in data["rounds"]}
schedule = Path("global-schedule.json")
if schedule.exists():
    for item in json.loads(schedule.read_text()):
        market = str(item.get("country","")).upper()
        market = {"NET":"INT","EN":"INT","GB":"UK"}.get(market,market)
        rid = str(item.get("round",""))
        if market not in DOMAINS or not rid.isdigit():
            continue
        try:
            end = datetime.fromisoformat(item["end_date"].replace("Z","+00:00"))
            if end > datetime.now(timezone.utc):
                continue
        except (ValueError, KeyError, TypeError):
            continue
        key = (market,rid)
        r = known.setdefault(key,dict(community=market,round=rid,name=item.get("round_name",""),players=[]))
        r.update(year=end.year,source=f"https://www.{DOMAINS[market]}/page/speed/round/{rid}/ranking/player")
# Persist official schedule IDs, including rounds not yet completed.
queue_path = Path("round-queue.json")
queue = json.loads(queue_path.read_text()) if queue_path.exists() else {}
official = Path("rounds.json")
if official.exists():
    for source in json.loads(official.read_text()).get("sources",{}).values():
        if source.get("error"):
            continue
        for item in source.get("rounds",[]):
            market, rid = item.get("community"), str(item.get("id",""))
            if market not in DOMAINS or not rid.isdigit():
                continue
            qkey = market+":"+rid
            queue[qkey] = dict(community=market,round=rid,name=item.get("name",""),year=None,source=f"https://www.{DOMAINS[market]}/page/speed/round/{rid}/ranking/player",players=[])
queue_path.write_text(json.dumps(queue,ensure_ascii=False,indent=2)+"\n")
# Probe public rankings without assuming that an available ranking is final.
for item in queue.values():
    known.setdefault((item["community"],item["round"]),item)
for key,r in known.items():
    try:
        fresh = all_players(r["source"])
        if len(fresh) < len(r.get("players",[])):
            raise ValueError("Ranking smaller than cached data")
        r["players"] = fresh
        r["completionVerified"] = False
        print("Imported",key,len(fresh))
    except Exception as exc:
        print("Retaining cached round",key,str(exc))
    path.write_text(json.dumps({"rounds":[x for x in known.values() if x.get("players")]},ensure_ascii=False,indent=2)+"\n")
