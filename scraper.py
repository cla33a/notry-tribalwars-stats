import json, re, urllib.request
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from pathlib import Path

path = Path("rounds.json")
old = json.loads(path.read_text()) if path.exists() else {}
communities = re.findall(r'code:"([^"]+)",name:"[^"]+",flag:"[^"]+",domain:"([^"]+)"', Path("index.html").read_text())
sources = {}
for code, domain in communities:
    for status, suffix in [("active","p"), ("upcoming","future")]:
        key = code + ":" + status
        url = f"https://www.{domain}/page/speed/rounds/{suffix}"
        try:
            request = urllib.request.Request(url, headers={"User-Agent":"NoTry public schedule tracker/2.0"})
            with urllib.request.urlopen(request, timeout=20) as response:
                soup = BeautifulSoup(response.read(), "html.parser")
            if not any("/speed/rounds/future" in a.get("href","") for a in soup.find_all("a")):
                raise ValueError("Schedule navigation not found")
            rows = []
            for h in soup.find_all(re.compile("^h[1-6]$")):
                match = re.match(r"#(\d+)\s*(.*)", h.get_text(" ", strip=True))
                if not match:
                    continue
                table = h.find_next("table")
                if table is None:
                    raise ValueError("Round table missing")
                fields = []
                for tr in table.find_all("tr"):
                    cells = tr.find_all(["td","th"], recursive=False)
                    if len(cells) >= 2:
                        fields.append([cells[0].get_text(" ",strip=True), cells[1].get_text(" ",strip=True)])
                if len(fields) < 2:
                    raise ValueError("Round fields missing")
                rows.append(dict(id=match[1],name=match[2],community=code,status=status,start=fields[0][1],end=fields[1][1],url=url))
            sources[key] = dict(rounds=rows, error=None, checked=datetime.now(timezone.utc).isoformat())
        except Exception as exc:
            sources[key] = dict(old.get("sources",{}).get(key,{"rounds":[]}),error=str(exc))
path.write_text(json.dumps({"updated":datetime.now(timezone.utc).isoformat(),"sources":sources},ensure_ascii=False,indent=2)+"\n")
