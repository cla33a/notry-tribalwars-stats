"""NoTry scoring for verified final player placements."""
def points(rank):
    if not isinstance(rank, int) or isinstance(rank, bool) or rank < 1:
        raise ValueError("Invalid final rank")
    return 100 if rank == 1 else 70 if rank == 2 else 50 if rank == 3 else 25 if rank <= 10 else 10 if rank <= 20 else 0

def ranking(results, community, year):
    players = {}
    seen = set()
    for row in results:
        if row["community"] != community or row["year"] != year:
            continue
        key = (row["round"], row["player"])
        if key in seen:
            continue
        seen.add(key)
        score = points(row["rank"])
        p = players.setdefault(row["player"], {"player":row["player"],"points":0,"rounds":0,"wins":0})
        p["points"] += score
        p["rounds"] += 1
        p["wins"] += int(row["rank"] == 1)
    # Explicit manual adjustment, separate from earned points.
    for p in players.values():
        p["manual_adjustment"] = 0
    if "NoTry?" in players:
        p = players["NoTry?"]
        highest = max(x["points"] for x in players.values())
        p["manual_adjustment"] = max(0, highest + 1 - p["points"])
    return sorted(players.values(), key=lambda p:(-(p["points"]+p["manual_adjustment"]),-p["wins"],p["player"].casefold()))
