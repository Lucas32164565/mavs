import json, urllib.request, datetime
BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"

def get(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def num(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def score(c):
    s = c.get("score")
    return int(num(s.get("value") if isinstance(s, dict) else s))

def minutes(v):
    return num(str(v).split(":")[0])

games, upcoming = [], []
for e in get("/teams/6/schedule").get("events", []):
    comp = e["competitions"][0]
    me = next(c for c in comp["competitors"] if c["team"]["abbreviation"] == "DAL")
    op = next(c for c in comp["competitors"] if c is not me)
    g = {"id": e["id"], "date": e["date"], "home": me["homeAway"] == "home",
         "opp": op["team"]["displayName"],
         "abbr": op["team"]["abbreviation"]}
    if comp["status"]["type"]["completed"]:
        g.update(us=score(me), them=score(op))
        games.append(g)
    elif comp["status"]["type"].get("state") == "pre":
        upcoming.append(g)

games.sort(key=lambda g: g["date"])
upcoming.sort(key=lambda g: g["date"])

for g in games:
    g["players"] = []
    box = get("/summary?event=" + g["id"])["boxscore"]
    for team in box.get("players", []):
        if team["team"]["abbreviation"] != "DAL": continue
        st = team["statistics"][0]
        labels = st.get("labels") or st.get("names")
        for a in st["athletes"]:
            if a.get("didNotPlay") or not a.get("stats"): continue
            r = dict(zip(labels, a["stats"]))
            made_att = lambda k: [num(x) for x in (r.get(k, "0-0").split("-") + ["0"])[:2]]
            g["players"].append({"name": a["athlete"]["displayName"],
                "id": a["athlete"].get("id"),
                "min": minutes(r.get("MIN")), "pts": num(r.get("PTS")),
                "reb": num(r.get("REB")), "ast": num(r.get("AST")),
                "fga": made_att("FG")[1], "fta": made_att("FT")[1]})

if games and not any(g["players"] for g in games):
    raise SystemExit("선수 기록을 읽지 못했습니다. ESPN 자료 형식을 확인하세요.")

with open("data.json", "w", encoding="utf-8") as f:
    json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "games": games, "upcoming": upcoming[:5]}, f, ensure_ascii=False)
print("완료:", len(games), "경기")
