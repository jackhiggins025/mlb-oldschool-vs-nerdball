"""Fetch real MLB player statistics from MLB Stats API and Baseball Savant.

Sources:
- MLB Stats API: https://statsapi.mlb.com/api/v1/stats
- Baseball Savant Statcast CSV leaderboards: https://baseballsavant.mlb.com/leaderboard/
"""

from __future__ import annotations

import csv
import io
import json
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = "mlb-oldschool-vs-nerdball/1.0 (https://github.com/jackhiggins025/mlb-oldschool-vs-nerdball)"


def _get_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8-sig")


def _get_json(url: str, timeout: int = 30) -> dict[str, Any]:
    return json.loads(_get_text(url, timeout=timeout))


def _safe_float(val: Any, default: float | None = None) -> float | None:
    if val is None or val == "" or val == ".---" or val == "-.--":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _safe_int(val: Any, default: int = 0) -> int:
    if val is None or val == "":
        return default
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def parse_ip(ip_str: Any) -> float:
    """Convert MLB innings pitched notation (e.g. '192.2') to true decimal innings (192.667)."""
    if ip_str is None or ip_str == "":
        return 0.0
    s = str(ip_str).strip()
    if "." not in s:
        return float(s)
    whole, frac = s.split(".", 1)
    outs = int(frac[:1]) if frac else 0
    return int(whole) + (outs / 3.0)


def fetch_mlb_hitters(season: int = 2026) -> list[dict[str, Any]]:
    """Fetch all qualified MLB hitters for a season from MLB Stats API."""
    url = (
        f"https://statsapi.mlb.com/api/v1/stats"
        f"?stats=season&group=hitting&season={season}&playerPool=QUALIFIED&limit=300"
    )
    data = _get_json(url)
    splits = data.get("stats", [{}])[0].get("splits", [])
    players: list[dict[str, Any]] = []
    for sp in splits:
        p = sp.get("player", {})
        team = sp.get("team", {})
        pos = sp.get("position", {})
        st = sp.get("stat", {})
        pa = _safe_int(st.get("plateAppearances"))
        ab = _safe_int(st.get("atBats"))
        hits = _safe_int(st.get("hits"))
        doubles = _safe_int(st.get("doubles"))
        triples = _safe_int(st.get("triples"))
        hr = _safe_int(st.get("homeRuns"))
        singles = max(0, hits - doubles - triples - hr)
        bb = _safe_int(st.get("baseOnBalls"))
        ibb = _safe_int(st.get("intentionalWalks"))
        hbp = _safe_int(st.get("hitByPitch"))
        sf = _safe_int(st.get("sacFlies"))
        so = _safe_int(st.get("strikeOuts"))
        avg = _safe_float(st.get("avg"), 0.0) or 0.0
        obp = _safe_float(st.get("obp"), 0.0) or 0.0
        slg = _safe_float(st.get("slg"), 0.0) or 0.0
        ops = _safe_float(st.get("ops"), obp + slg) or (obp + slg)
        players.append(
            {
                "id": int(p["id"]),
                "name": p.get("fullName", "Unknown"),
                "team": team.get("abbreviation") or team.get("name", "MLB"),
                "team_name": team.get("name", "MLB"),
                "position": pos.get("abbreviation", "DH"),
                "player_type": "hitter",
                "season": season,
                "age": _safe_int(st.get("age")),
                "games": _safe_int(st.get("gamesPlayed")),
                "pa": pa,
                "ab": ab,
                "runs": _safe_int(st.get("runs")),
                "hits": hits,
                "singles": singles,
                "doubles": doubles,
                "triples": triples,
                "hr": hr,
                "rbi": _safe_int(st.get("rbi")),
                "sb": _safe_int(st.get("stolenBases")),
                "bb": bb,
                "ibb": ibb,
                "hbp": hbp,
                "sf": sf,
                "so": so,
                "avg": round(avg, 3),
                "obp": round(obp, 3),
                "slg": round(slg, 3),
                "ops": round(ops, 3),
            }
        )
    return players


def fetch_mlb_pitchers(season: int = 2026, min_reliever_ip: float = 50.0, min_saves: int = 12) -> list[dict[str, Any]]:
    """Fetch qualified starters + prominent relievers/closers for a season from MLB Stats API."""
    url_q = (
        f"https://statsapi.mlb.com/api/v1/stats"
        f"?stats=season&group=pitching&season={season}&playerPool=QUALIFIED&limit=200"
    )
    url_all = (
        f"https://statsapi.mlb.com/api/v1/stats"
        f"?stats=season&group=pitching&season={season}&playerPool=ALL&limit=500&sortStat=inningsPitched"
    )
    q_splits = _get_json(url_q).get("stats", [{}])[0].get("splits", [])
    all_splits = _get_json(url_all).get("stats", [{}])[0].get("splits", [])

    q_ids = {int(sp["player"]["id"]) for sp in q_splits if "player" in sp}
    by_id: dict[int, dict[str, Any]] = {}

    for sp in q_splits + all_splits:
        p = sp.get("player", {})
        pid = int(p["id"])
        if pid in by_id:
            continue
        st = sp.get("stat", {})
        ip = parse_ip(st.get("inningsPitched"))
        gs = _safe_int(st.get("gamesStarted"))
        saves = _safe_int(st.get("saves"))
        is_qualified = pid in q_ids
        # Keep all qualified starters, plus notable starters (>= 110 IP) and top relievers (>= 50 IP or >= 12 SV)
        is_notable_sp = gs >= 15 and ip >= 110.0
        is_notable_rp = gs <= 5 and (ip >= min_reliever_ip or (saves >= min_saves and ip >= 35.0))
        if not (is_qualified or is_notable_sp or is_notable_rp):
            continue

        team = sp.get("team", {})
        era = _safe_float(st.get("era"), 4.50) or 4.50
        whip = _safe_float(st.get("whip"), 1.30) or 1.30
        bf = _safe_int(st.get("battersFaced"))
        so = _safe_int(st.get("strikeOuts"))
        bb = _safe_int(st.get("baseOnBalls"))
        hbp = _safe_int(st.get("hitByPitch"))
        hr = _safe_int(st.get("homeRuns"))
        role = "SP" if gs >= 10 else "RP"

        by_id[pid] = {
            "id": pid,
            "name": p.get("fullName", "Unknown"),
            "team": team.get("abbreviation") or team.get("name", "MLB"),
            "team_name": team.get("name", "MLB"),
            "position": role,
            "player_type": "pitcher",
            "season": season,
            "qualified": is_qualified,
            "age": _safe_int(st.get("age")),
            "games": _safe_int(st.get("gamesPlayed")),
            "gs": gs,
            "cg": _safe_int(st.get("completeGames")),
            "sho": _safe_int(st.get("shutouts")),
            "wins": _safe_int(st.get("wins")),
            "losses": _safe_int(st.get("losses")),
            "saves": saves,
            "holds": _safe_int(st.get("holds")),
            "ip_display": str(st.get("inningsPitched", "0.0")),
            "ip": round(ip, 2),
            "bf": bf,
            "hits_allowed": _safe_int(st.get("hits")),
            "er": _safe_int(st.get("earnedRuns")),
            "hr_allowed": hr,
            "bb": bb,
            "hbp": hbp,
            "so": so,
            "era": round(era, 2),
            "whip": round(whip, 2),
        }

    return list(by_id.values())


def fetch_savant_batter_expected(season: int = 2026) -> dict[int, dict[str, float | None]]:
    """Fetch Baseball Savant expected statistics (wOBA, xwOBA, xBA, xSLG) for batters."""
    url = (
        f"https://baseballsavant.mlb.com/leaderboard/expected_statistics"
        f"?type=batter&year={season}&position=&team=&min=q&csv=true"
    )
    text = _get_text(url)
    out: dict[int, dict[str, float | None]] = {}
    for row in csv.DictReader(io.StringIO(text)):
        pid = _safe_int(row.get("player_id"))
        if pid:
            out[pid] = {
                "savant_woba": _safe_float(row.get("woba")),
                "xwoba": _safe_float(row.get("est_woba")),
                "xba": _safe_float(row.get("est_ba")),
                "xslg": _safe_float(row.get("est_slg")),
            }
    return out


def fetch_savant_batter_statcast(season: int = 2026) -> dict[int, dict[str, float | None]]:
    """Fetch Baseball Savant exit velocity, Barrel%, and HardHit% for batters."""
    url = (
        f"https://baseballsavant.mlb.com/leaderboard/statcast"
        f"?type=batter&year={season}&position=&team=&min=q&csv=true"
    )
    text = _get_text(url)
    out: dict[int, dict[str, float | None]] = {}
    for row in csv.DictReader(io.StringIO(text)):
        pid = _safe_int(row.get("player_id"))
        if pid:
            out[pid] = {
                "avg_ev": _safe_float(row.get("avg_hit_speed")),
                "max_ev": _safe_float(row.get("max_hit_speed")),
                "barrel_pct": _safe_float(row.get("brl_percent")),
                "hard_hit_pct": _safe_float(row.get("ev95percent")),
            }
    return out


def fetch_savant_pitcher_expected(season: int = 2026) -> dict[int, dict[str, float | None]]:
    """Fetch Baseball Savant pitcher expected stats (xERA, xwOBA allowed)."""
    url = (
        f"https://baseballsavant.mlb.com/leaderboard/expected_statistics"
        f"?type=pitcher&year={season}&position=&team=&min=100&csv=true"
    )
    text = _get_text(url)
    out: dict[int, dict[str, float | None]] = {}
    for row in csv.DictReader(io.StringIO(text)):
        pid = _safe_int(row.get("player_id"))
        if pid:
            out[pid] = {
                "xera": _safe_float(row.get("xera")),
                "xwoba_allowed": _safe_float(row.get("est_woba")),
            }
    return out


def _fetch_single_historical_stat(person_id: int, season: int, group: str) -> dict[str, Any] | None:
    """Fetch one player's verified MLB Stats API season stat line for a historical year."""
    url = (
        f"https://statsapi.mlb.com/api/v1/people/{person_id}"
        f"?hydrate=stats(group=[{group}],type=[season],season={season})"
    )
    data = _get_json(url)
    people = data.get("people", [])
    if not people:
        return None
    person = people[0]
    stats_blocks = person.get("stats", [])
    if not stats_blocks:
        return None
    splits = stats_blocks[0].get("splits", [])
    if not splits:
        return None
    # Prefer combined total split if traded mid-season (no team key), else first split
    sp = next((s for s in splits if "team" not in s), splits[0])
    st = sp.get("stat", {})
    team = sp.get("team", {})
    pos = person.get("primaryPosition", {}).get("abbreviation", "P" if group == "pitching" else "DH")

    if group == "hitting":
        hits = _safe_int(st.get("hits"))
        doubles = _safe_int(st.get("doubles"))
        triples = _safe_int(st.get("triples"))
        hr = _safe_int(st.get("homeRuns"))
        return {
            "id": person_id,
            "name": person.get("fullName", "Unknown"),
            "team": team.get("abbreviation") or team.get("name", "MLB"),
            "position": pos,
            "player_type": "hitter",
            "season": season,
            "games": _safe_int(st.get("gamesPlayed")),
            "pa": _safe_int(st.get("plateAppearances")),
            "ab": _safe_int(st.get("atBats")),
            "runs": _safe_int(st.get("runs")),
            "hits": hits,
            "singles": max(0, hits - doubles - triples - hr),
            "doubles": doubles,
            "triples": triples,
            "hr": hr,
            "rbi": _safe_int(st.get("rbi")),
            "sb": _safe_int(st.get("stolenBases")),
            "bb": _safe_int(st.get("baseOnBalls")),
            "ibb": _safe_int(st.get("intentionalWalks")),
            "hbp": _safe_int(st.get("hitByPitch")),
            "sf": _safe_int(st.get("sacFlies")),
            "so": _safe_int(st.get("strikeOuts")),
            "avg": round(_safe_float(st.get("avg"), 0.0) or 0.0, 3),
            "obp": round(_safe_float(st.get("obp"), 0.0) or 0.0, 3),
            "slg": round(_safe_float(st.get("slg"), 0.0) or 0.0, 3),
            "ops": round(_safe_float(st.get("ops"), 0.0) or 0.0, 3),
        }
    else:
        ip = parse_ip(st.get("inningsPitched"))
        gs = _safe_int(st.get("gamesStarted"))
        return {
            "id": person_id,
            "name": person.get("fullName", "Unknown"),
            "team": team.get("abbreviation") or team.get("name", "MLB"),
            "position": "SP" if gs >= 10 else "RP",
            "player_type": "pitcher",
            "season": season,
            "games": _safe_int(st.get("gamesPlayed")),
            "gs": gs,
            "cg": _safe_int(st.get("completeGames")),
            "sho": _safe_int(st.get("shutouts")),
            "wins": _safe_int(st.get("wins")),
            "losses": _safe_int(st.get("losses")),
            "saves": _safe_int(st.get("saves")),
            "ip_display": str(st.get("inningsPitched", "0.0")),
            "ip": round(ip, 2),
            "bf": _safe_int(st.get("battersFaced")),
            "hits_allowed": _safe_int(st.get("hits")),
            "er": _safe_int(st.get("earnedRuns")),
            "hr_allowed": _safe_int(st.get("homeRuns")),
            "bb": _safe_int(st.get("baseOnBalls")),
            "hbp": _safe_int(st.get("hitByPitch")),
            "so": _safe_int(st.get("strikeOuts")),
            "era": round(_safe_float(st.get("era"), 4.50) or 4.50, 2),
            "whip": round(_safe_float(st.get("whip"), 1.30) or 1.30, 2),
        }


CLASSIC_DEBATE_SPECS = [
    {
        "slug": "2017-al-mvp",
        "title": "2017 AL MVP: Batting Title vs. Statcast Monster",
        "subtitle": "Jose Altuve (.346 AVG, 204 H) vs. Aaron Judge (52 HR, 127 BB, 1.049 OPS)",
        "season": 2017,
        "group": "hitting",
        "old_head_id": 514888,  # Jose Altuve
        "nerd_id": 592450,      # Aaron Judge
        "context": "Altuve won MVP with a .346 average, 204 hits, and 32 steals. Judge led the AL in HR, Runs, BB, and OPS+ while crushing Statcast exit velocity records.",
    },
    {
        "slug": "2012-al-mvp",
        "title": "2012 AL MVP: The Triple Crown vs. The 5-Tool Phenom",
        "subtitle": "Miguel Cabrera (.330 / 44 HR / 139 RBI) vs. Mike Trout (.326, 49 SB, 129 R)",
        "season": 2012,
        "group": "hitting",
        "old_head_id": 408234,  # Miguel Cabrera
        "nerd_id": 545361,      # Mike Trout
        "context": "The ultimate civil war in baseball analytics. Cabrera won MLB's first Triple Crown in 45 years; 20-year-old Trout posted a generational OBP/speed/all-around WAR season.",
    },
    {
        "slug": "2018-nl-cy-young",
        "title": "2018 NL Cy Young: Does Pitcher Win-Loss Still Matter?",
        "subtitle": "Max Scherzer (18-7, 300 K) vs. Jacob deGrom (10-9, 1.70 ERA, 1.98 FIP)",
        "season": 2018,
        "group": "pitching",
        "old_head_id": 453286,  # Max Scherzer
        "nerd_id": 594798,      # Jacob deGrom
        "context": "Old Heads gasped at a 10-9 pitcher winning the Cy Young, while Nerds pointed to deGrom's 1.70 ERA and sub-2.00 FIP behind an allergic-to-run-support Mets offense.",
    },
    {
        "slug": "2010-al-cy-young",
        "title": "2010 AL Cy Young: 21 Wins vs. King Felix",
        "subtitle": "CC Sabathia (21-7, 3.18 ERA) vs. Felix Hernandez (13-12, 2.27 ERA)",
        "season": 2010,
        "group": "pitching",
        "old_head_id": 282332,  # CC Sabathia
        "nerd_id": 433587,      # Felix Hernandez
        "context": "The watershed moment that broke the 20-win Cy Young requirement forever. Felix won the award with just 13 wins because his run prevention and FIP lapped the league.",
    },
    {
        "slug": "2016-al-cy-young",
        "title": "2016 AL Cy Young: 22-4 Run Support vs. Strikeout Dominance",
        "subtitle": "Rick Porcello (22-4, 3.15 ERA) vs. Justin Verlander (16-9, 254 K, 3.04 ERA)",
        "season": 2016,
        "group": "pitching",
        "old_head_id": 519144,  # Rick Porcello
        "nerd_id": 434378,      # Justin Verlander
        "context": "Porcello edged Verlander by 5 voting points despite fewer first-place votes—backed by 22 wins on a powerhouse Red Sox offense while Verlander led in K, WHIP, and ERA.",
    },
    {
        "slug": "2023-avg-vs-tto",
        "title": "2023 Style Clash: Pure Contact vs. Three True Outcomes",
        "subtitle": "Luis Arraez (.354 AVG, 203 H) vs. Kyle Schwarber (.197 AVG, 47 HR, 126 BB)",
        "season": 2023,
        "group": "hitting",
        "old_head_id": 650333,  # Luis Arraez
        "nerd_id": 656941,      # Kyle Schwarber
        "context": "Two polar-opposite philosophies in the same league: Arraez chased .400 with slap singles; Schwarber batted under the Mendoza Line yet walked 126 times and mashed 47 bombs.",
    },
]


def fetch_classic_debates() -> list[dict[str, Any]]:
    """Fetch real MLB Stats API data for all Classic Debates."""
    debates: list[dict[str, Any]] = []
    for spec in CLASSIC_DEBATE_SPECS:
        p1 = _fetch_single_historical_stat(spec["old_head_id"], spec["season"], spec["group"])
        p2 = _fetch_single_historical_stat(spec["nerd_id"], spec["season"], spec["group"])
        if p1 and p2:
            debates.append(
                {
                    "slug": spec["slug"],
                    "title": spec["title"],
                    "subtitle": spec["subtitle"],
                    "season": spec["season"],
                    "group": spec["group"],
                    "context": spec["context"],
                    "old_head_pick": p1,
                    "nerd_pick": p2,
                }
            )
    return debates


def fetch_all_data(season: int = 2026) -> dict[str, Any]:
    """Fetch and merge MLB Stats API + Baseball Savant data for the target season."""
    hitters = fetch_mlb_hitters(season)
    pitchers = fetch_mlb_pitchers(season)

    savant_exp = fetch_savant_batter_expected(season)
    savant_sc = fetch_savant_batter_statcast(season)
    savant_p = fetch_savant_pitcher_expected(season)

    for h in hitters:
        pid = h["id"]
        if pid in savant_exp:
            h.update(savant_exp[pid])
        if pid in savant_sc:
            h.update(savant_sc[pid])

    for p in pitchers:
        pid = p["id"]
        if pid in savant_p:
            p.update(savant_p[pid])

    debates = fetch_classic_debates()

    return {
        "season": season,
        "sources": [
            "MLB Stats API (statsapi.mlb.com)",
            "Baseball Savant Statcast Leaderboards (baseballsavant.mlb.com)",
        ],
        "hitters": hitters,
        "pitchers": pitchers,
        "classic_debates": debates,
    }


if __name__ == "__main__":
    out_path = Path("data/raw_mlb_2026.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = fetch_all_data(2026)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        f"Fetched season {payload['season']}: "
        f"{len(payload['hitters'])} hitters, "
        f"{len(payload['pitchers'])} pitchers, "
        f"{len(payload['classic_debates'])} classic debates -> {out_path}"
    )
