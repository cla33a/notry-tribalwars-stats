import json
from urllib.parse import unquote
from urllib.request import urlopen
from pathlib import Path
from bs4 import BeautifulSoup

def parse_schedule(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for node in soup.select(".game-round[data-data]"):
        d = json.loads(unquote(node["data-data"]))
        row = {k:d[k] for k in ("country","round","round_name","start_date","end_date","speed","speed_units","player_limit","isOver","isRunning")}
        rows[(row["country"],row["round"])] = row
    if not rows:
        raise ValueError("No schedule records")
    return list(rows.values())

if __name__ == "__main__":
    try:
        with urlopen("https://twspeeds.net/net/rounds", timeout=30) as response:
            rows = parse_schedule(response.read())
        Path("global-schedule.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2)+"\n")
    except Exception as exc:
        print("Schedule unavailable; retaining cache:", exc)
