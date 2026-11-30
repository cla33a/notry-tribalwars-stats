import json, time, urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup

path = Path("tribe-results.json")
cached = json.loads(path.read_text()) if path.exists() else {"rounds":[]}
known = {(r["community"],str(r["round"])):r for r in cached["rounds"]}
queue = Path("round-queue.json")
if queue.exists():
    for r in json.loads(queue.read_text()).values():
        key = (r["community"],str(r["round"]))
        url = r["source"].rsplit("/",1)[0]+"/tribe"
        try:
            pending, visited, tribes = [url], set(), {}
            while pending:
                page = pending.pop(0)
                if page in visited: continue
                if len(visited)>=500: raise ValueError("Pagination limit")
                visited.add(page)
                req = urllib.request.Request(page,headers={"User-Agent":"NoTry public ranking tracker"})
                with urllib.request.urlopen(req,timeout=15) as response:
                    soup = BeautifulSoup(response.read(),"html.parser")
                table = soup.select_one("table.ranking-table")
                if not table: raise ValueError("Ranking unavailable")
                for tr in table.select("tr"):
                    cells = [c.get_text(" ",strip=True) for c in tr.find_all("td")]
                    if len(cells)>=2 and cells[0].isdigit():
                        tribes[cells[1]]=dict(rank=int(cells[0]),name=cells[1],fields=cells[2:])
                for a in soup.select("a[href]"):
                    target=urljoin(page,a["href"])
                    u,b=urlsplit(target),urlsplit(url)
                    if u.netloc==b.netloc and u.path==b.path and u.query and target not in visited and target not in pending: pending.append(target)
                time.sleep(0.5)
            if not tribes or len(tribes)<len(known.get(key,{}).get("tribes",[])): raise ValueError("Empty or smaller ranking")
            known[key]=dict(community=key[0],round=key[1],source=url,tribes=sorted(tribes.values(),key=lambda x:x["rank"]),completionVerified=False)
        except Exception as exc:
            print("Tribe ranking unavailable",key,str(exc))
        path.write_text(json.dumps({"rounds":list(known.values())},ensure_ascii=False,indent=2)+"\n")
