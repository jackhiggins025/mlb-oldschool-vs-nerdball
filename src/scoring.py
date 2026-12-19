"""MLB Player True Value Scoring Engine: Old Head vs. Computer Nerd Ball.

Computes transparent, reproducible 0-100 ratings for MLB hitters and pitchers:
- Old Head Score (Back-of-the-Baseball-Card stats)
- Computer Nerd Score (Sabermetrics & Statcast)
- Disagreement Index (Nerd Score - Old Head Score)
- Fun Archetype Labels
"""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path
from typing import Any

# Standard modern linear weights for wOBA (FanGraphs 2024-2026 scale proxy)
WOBA_WEIGHTS = {
    "ubb": 0.690,
    "hbp": 0.722,
    "single": 0.883,
    "double": 1.244,
    "triple": 1.569,
    "hr": 2.004,
}
FIP_CONSTANT = 3.15

TEAM_ABBR = {
    "Arizona Diamondbacks": "ARI", "Athletics": "ATH", "Oakland Athletics": "OAK",
    "Atlanta Braves": "ATL", "Baltimore Orioles": "BAL", "Boston Red Sox": "BOS",
    "Chicago Cubs": "CHC", "Chicago White Sox": "CWS", "Cincinnati Reds": "CIN",
    "Cleveland Guardians": "CLE", "Cleveland Indians": "CLE", "Colorado Rockies": "COL",
    "Detroit Tigers": "DET", "Houston Astros": "HOU", "Kansas City Royals": "KC",
    "Los Angeles Angels": "LAA", "Los Angeles Dodgers": "LAD", "Miami Marlins": "MIA",
    "Milwaukee Brewers": "MIL", "Minnesota Twins": "MIN", "New York Mets": "NYM",
    "New York Yankees": "NYY", "Philadelphia Phillies": "PHI", "Pittsburgh Pirates": "PIT",
    "San Diego Padres": "SD", "San Francisco Giants": "SF", "Seattle Mariners": "SEA",
    "St. Louis Cardinals": "STL", "Tampa Bay Rays": "TB", "Texas Rangers": "TEX",
    "Toronto Blue Jays": "TOR", "Washington Nationals": "WSH",
}


def normalize_team_abbr(team: str) -> str:
    return TEAM_ABBR.get(team, team[:3].upper() if len(team) > 3 else team)

LG_WOBA = 0.315
WOBA_SCALE = 1.20


def compute_hitter_derived(player: dict[str, Any]) -> dict[str, Any]:
    """Compute sabermetric rate stats (ISO, BB%, K%, wOBA, wRC+ proxy) for a hitter."""
    pa = max(1, int(player.get("pa", 0)))
    ab = max(1, int(player.get("ab", 0)))
    bb = int(player.get("bb", 0))
    ibb = int(player.get("ibb", 0))
    ubb = max(0, bb - ibb)
    hbp = int(player.get("hbp", 0))
    sf = int(player.get("sf", 0))
    so = int(player.get("so", 0))
    singles = int(player.get("singles", 0))
    doubles = int(player.get("doubles", 0))
    triples = int(player.get("triples", 0))
    hr = int(player.get("hr", 0))

    avg = float(player.get("avg", 0.0))
    slg = float(player.get("slg", 0.0))
    iso = max(0.0, slg - avg)
    bb_pct = (bb / pa) * 100.0
    k_pct = (so / pa) * 100.0

    denom = max(1, ab + ubb + sf + hbp)
    woba_calc = (
        WOBA_WEIGHTS["ubb"] * ubb
        + WOBA_WEIGHTS["hbp"] * hbp
        + WOBA_WEIGHTS["single"] * singles
        + WOBA_WEIGHTS["double"] * doubles
        + WOBA_WEIGHTS["triple"] * triples
        + WOBA_WEIGHTS["hr"] * hr
    ) / denom

    # Prefer Baseball Savant's official wOBA when present, else our exact linear-weights wOBA
    woba = float(player["savant_woba"]) if player.get("savant_woba") is not None else woba_calc
    xwoba = float(player["xwoba"]) if player.get("xwoba") is not None else woba
    # wRC+ proxy centered around 100
    wrc_plus_proxy = round(100.0 + ((woba - LG_WOBA) / WOBA_SCALE) * 840.0)

    out = dict(player)
    out.update(
        {
            "iso": round(iso, 3),
            "bb_pct": round(bb_pct, 1),
            "k_pct": round(k_pct, 1),
            "woba": round(woba, 3),
            "xwoba": round(xwoba, 3),
            "wrc_plus": int(wrc_plus_proxy),
            "has_statcast": player.get("xwoba") is not None and player.get("barrel_pct") is not None,
        }
    )
    return out


def compute_pitcher_derived(player: dict[str, Any]) -> dict[str, Any]:
    """Compute sabermetric rate stats (FIP, K/9, BB/9, HR/9, K-BB%, Run Value proxy) for a pitcher."""
    ip = max(0.33, float(player.get("ip", 0.0)))
    bf = max(1, int(player.get("bf", 0)))
    so = int(player.get("so", 0))
    bb = int(player.get("bb", 0))
    hbp = int(player.get("hbp", 0))
    hr = int(player.get("hr_allowed", 0))
    wins = int(player.get("wins", 0))
    saves = int(player.get("saves", 0))

    fip = ((13.0 * hr + 3.0 * (bb + hbp) - 2.0 * so) / ip) + FIP_CONSTANT
    k_per_9 = (so * 9.0) / ip
    bb_per_9 = (bb * 9.0) / ip
    hr_per_9 = (hr * 9.0) / ip
    k_pct = (so / bf) * 100.0
    bb_pct = (bb / bf) * 100.0
    k_minus_bb_pct = k_pct - bb_pct

    xera = float(player["xera"]) if player.get("xera") is not None else fip
    # Pitching Run Value proxy: runs saved vs 4.20 league average FIP over IP
    fip_run_value = ((4.20 - fip) * ip) / 9.0
    # Old Head "Decisions & Closings" composite so both 18-win SPs and 40-save RPs earn Old Head credit
    old_head_decisions = wins + (0.45 * saves)

    out = dict(player)
    out.update(
        {
            "fip": round(fip, 2),
            "xera": round(xera, 2),
            "k_per_9": round(k_per_9, 2),
            "bb_per_9": round(bb_per_9, 2),
            "hr_per_9": round(hr_per_9, 2),
            "k_pct": round(k_pct, 1),
            "bb_pct": round(bb_pct, 1),
            "k_minus_bb_pct": round(k_minus_bb_pct, 1),
            "fip_run_value": round(fip_run_value, 1),
            "old_head_decisions": round(old_head_decisions, 2),
            "has_statcast": player.get("xera") is not None,
        }
    )
    return out


def _pool_stats(records: list[dict[str, Any]], keys: list[str]) -> dict[str, tuple[float, float]]:
    """Compute (mean, stdev) across a player pool for each metric key."""
    stats_map: dict[str, tuple[float, float]] = {}
    for k in keys:
        vals = [float(r[k]) for r in records if r.get(k) is not None]
        if len(vals) >= 2:
            mean = statistics.mean(vals)
            std = statistics.pstdev(vals) or 1.0
        elif len(vals) == 1:
            mean, std = vals[0], 1.0
        else:
            mean, std = 0.0, 1.0
        stats_map[k] = (mean, std)
    return stats_map


def _z_to_score(weighted_z: float) -> float:
    """Map a weighted z-score smoothly onto a 0-100 scale centered around 52.

    Uses a logistic-compressed curve blended with linear scaling so average = ~52,
    +1.0 SD = ~75, +2.0 SD = ~90, +3.0 SD = ~98, -2.0 SD = ~14.
    """
    # Logistic curve: 100 / (1 + exp(-1.05 * (z - 0.05)))
    raw = 100.0 / (1.0 + math.exp(-1.12 * (weighted_z - 0.05)))
    return round(max(1.0, min(99.9, raw)), 1)


def _weighted_z(
    record: dict[str, Any],
    weights: list[tuple[str, float, bool]],
    pool_stats: dict[str, tuple[float, float]],
) -> float:
    """Compute weighted z-score for one player.

    Each tuple is (field_name, weight, higher_is_better). Missing fields renormalize remaining weights.
    """
    total_w = 0.0
    total_z = 0.0
    for key, weight, higher_is_better in weights:
        val = record.get(key)
        if val is None or key not in pool_stats:
            continue
        mean, std = pool_stats[key]
        z = (float(val) - mean) / std
        if not higher_is_better:
            z = -z
        # Clamp extreme single-stat outliers slightly so one fluke metric doesn't distort everything
        z = max(-3.5, min(3.8, z))
        total_z += z * weight
        total_w += weight
    return (total_z / total_w) if total_w > 0 else 0.0


HITTER_OLD_HEAD_WEIGHTS: list[tuple[str, float, bool]] = [
    ("avg", 0.28, True),
    ("rbi", 0.24, True),
    ("hr", 0.16, True),
    ("hits", 0.14, True),
    ("runs", 0.10, True),
    ("sb", 0.08, True),
]

HITTER_NERD_WEIGHTS: list[tuple[str, float, bool]] = [
    ("xwoba", 0.24, True),
    ("woba", 0.18, True),
    ("obp", 0.15, True),
    ("iso", 0.13, True),
    ("bb_pct", 0.10, True),
    ("k_pct", 0.05, False),
    ("barrel_pct", 0.09, True),
    ("avg_ev", 0.06, True),
]

PITCHER_OLD_HEAD_WEIGHTS: list[tuple[str, float, bool]] = [
    ("old_head_decisions", 0.30, True),
    ("era", 0.30, False),
    ("wins", 0.16, True),
    ("ip", 0.12, True),
    ("so", 0.08, True),
    ("cg", 0.04, True),
]

PITCHER_NERD_WEIGHTS: list[tuple[str, float, bool]] = [
    ("fip", 0.28, False),
    ("xera", 0.20, False),
    ("k_minus_bb_pct", 0.22, True),
    ("whip", 0.12, False),
    ("k_per_9", 0.10, True),
    ("hr_per_9", 0.08, False),
]


def tag_archetype(player: dict[str, Any]) -> str:
    """Assign a fun, data-backed archetype label based on Old Head vs Nerd scores and profile."""
    oh = float(player["old_head_score"])
    nerd = float(player["nerd_score"])
    diff = float(player["disagreement"])
    ptype = player["player_type"]

    if oh >= 80.0 and nerd >= 80.0 and abs(diff) < 12.0:
        return "Unanimous Superstar"

    if ptype == "hitter":
        avg = float(player.get("avg", 0.0))
        iso = float(player.get("iso", 0.0))
        bb_pct = float(player.get("bb_pct", 0.0))
        hr = int(player.get("hr", 0))
        if diff <= -8.0 and avg >= 0.280 and iso < 0.145:
            return "Empty Batting Average"
        if diff >= 8.0 and avg <= 0.245 and (bb_pct >= 11.0 or hr >= 25):
            return "Three True Outcomes Demon"
        if diff <= -10.0 and oh >= 60.0:
            return "Old Head Folk Hero"
        if diff >= 10.0 and nerd >= 60.0:
            return "Statcast Darling"
        if diff <= -7.0:
            return "Old Head Folk Hero"
        if diff >= 7.0:
            return "Statcast Darling"
    else:
        wins = int(player.get("wins", 0))
        saves = int(player.get("saves", 0))
        if player.get("position") == "SP" and diff >= 9.0 and wins <= 10:
            return "Wins-Are-A-Team-Stat Victim"
        if saves >= 20 and diff <= -8.0:
            return "Old Head Folk Hero"
        if diff <= -10.0 and oh >= 58.0:
            return "Old Head Folk Hero"
        if diff >= 10.0 and nerd >= 58.0:
            return "Statcast Darling"
        if diff <= -7.0:
            return "Old Head Folk Hero"
        if diff >= 7.0:
            return "Statcast Darling"

    return "Balanced Ballplayer"


def blend_score(old_head_score: float, nerd_score: float, nerd_weight: float) -> float:
    """Compute blended player value for a philosophy slider in [0.0, 1.0] (0=Old Head, 1=Nerd)."""
    w = max(0.0, min(1.0, float(nerd_weight)))
    return round(((1.0 - w) * old_head_score) + (w * nerd_score), 1)


def score_hitters(raw_hitters: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, tuple[float, float]]]:
    """Derive metrics and score all hitters on 0-100 Old Head & Nerd scales."""
    enriched = [compute_hitter_derived(h) for h in raw_hitters]
    all_keys = list({k for k, _, _ in HITTER_OLD_HEAD_WEIGHTS + HITTER_NERD_WEIGHTS})
    pstats = _pool_stats(enriched, all_keys)

    scored: list[dict[str, Any]] = []
    for h in enriched:
        oh_z = _weighted_z(h, HITTER_OLD_HEAD_WEIGHTS, pstats)
        nerd_z = _weighted_z(h, HITTER_NERD_WEIGHTS, pstats)
        oh_score = _z_to_score(oh_z)
        nerd_score = _z_to_score(nerd_z)
        diff = round(nerd_score - oh_score, 1)
        row = dict(h)
        row["team_abbr"] = normalize_team_abbr(row.get("team", "MLB"))
        row["old_head_score"] = oh_score
        row["nerd_score"] = nerd_score
        row["disagreement"] = diff
        row["blended_50"] = blend_score(oh_score, nerd_score, 0.5)
        row["archetype"] = tag_archetype(row)
        scored.append(row)

    scored.sort(key=lambda x: x["blended_50"], reverse=True)
    return scored, pstats


def score_pitchers(raw_pitchers: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, tuple[float, float]]]:
    """Derive metrics and score all pitchers on 0-100 Old Head & Nerd scales."""
    enriched = [compute_pitcher_derived(p) for p in raw_pitchers]
    all_keys = list({k for k, _, _ in PITCHER_OLD_HEAD_WEIGHTS + PITCHER_NERD_WEIGHTS})
    pstats = _pool_stats(enriched, all_keys)

    scored: list[dict[str, Any]] = []
    for p in enriched:
        oh_z = _weighted_z(p, PITCHER_OLD_HEAD_WEIGHTS, pstats)
        nerd_z = _weighted_z(p, PITCHER_NERD_WEIGHTS, pstats)
        oh_score = _z_to_score(oh_z)
        nerd_score = _z_to_score(nerd_z)
        diff = round(nerd_score - oh_score, 1)
        row = dict(p)
        row["team_abbr"] = normalize_team_abbr(row.get("team", "MLB"))
        row["old_head_score"] = oh_score
        row["nerd_score"] = nerd_score
        row["disagreement"] = diff
        row["blended_50"] = blend_score(oh_score, nerd_score, 0.5)
        row["archetype"] = tag_archetype(row)
        scored.append(row)

    scored.sort(key=lambda x: x["blended_50"], reverse=True)
    return scored, pstats


def score_classic_debates(
    raw_debates: list[dict[str, Any]],
    hitter_stats: dict[str, tuple[float, float]],
    pitcher_stats: dict[str, tuple[float, float]],
) -> list[dict[str, Any]]:
    """Score historical Classic Debates on the exact same Old Head vs Nerd scales."""
    scored_debates: list[dict[str, Any]] = []
    for d in raw_debates:
        is_hit = d["group"] == "hitting"
        pstats = hitter_stats if is_hit else pitcher_stats
        oh_w = HITTER_OLD_HEAD_WEIGHTS if is_hit else PITCHER_OLD_HEAD_WEIGHTS
        nerd_w = HITTER_NERD_WEIGHTS if is_hit else PITCHER_NERD_WEIGHTS

        def _score_one(raw_p: dict[str, Any]) -> dict[str, Any]:
            rec = compute_hitter_derived(raw_p) if is_hit else compute_pitcher_derived(raw_p)
            oh = _z_to_score(_weighted_z(rec, oh_w, pstats))
            nerd = _z_to_score(_weighted_z(rec, nerd_w, pstats))
            rec["team_abbr"] = normalize_team_abbr(rec.get("team", "MLB"))
            rec["old_head_score"] = oh
            rec["nerd_score"] = nerd
            rec["disagreement"] = round(nerd - oh, 1)
            rec["blended_50"] = blend_score(oh, nerd, 0.5)
            rec["archetype"] = tag_archetype(rec)
            return rec

        p1 = _score_one(d["old_head_pick"])
        p2 = _score_one(d["nerd_pick"])
        oh_winner = p1["name"] if p1["old_head_score"] >= p2["old_head_score"] else p2["name"]
        nerd_winner = p1["name"] if p1["nerd_score"] >= p2["nerd_score"] else p2["name"]

        scored_debates.append(
            {
                "slug": d["slug"],
                "title": d["title"],
                "subtitle": d["subtitle"],
                "season": d["season"],
                "group": d["group"],
                "context": d["context"],
                "old_head_winner": oh_winner,
                "nerd_winner": nerd_winner,
                "split_verdict": oh_winner != nerd_winner,
                "players": [p1, p2],
            }
        )
    return scored_debates


def build_dataset(raw_path: Path, out_path: Path) -> dict[str, Any]:
    """Read raw fetched MLB JSON, score all players & debates, and export web-ready JSON."""
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    hitters, h_stats = score_hitters(raw["hitters"])
    pitchers, p_stats = score_pitchers(raw["pitchers"])
    debates = score_classic_debates(raw.get("classic_debates", []), h_stats, p_stats)

    all_players = hitters + pitchers
    top_old_head = sorted(all_players, key=lambda x: x["old_head_score"], reverse=True)[:10]
    top_nerd = sorted(all_players, key=lambda x: x["nerd_score"], reverse=True)[:10]
    biggest_old_head_bias = sorted(all_players, key=lambda x: x["disagreement"])[:10]
    biggest_nerd_bias = sorted(all_players, key=lambda x: x["disagreement"], reverse=True)[:10]

    output = {
        "meta": {
            "season": raw["season"],
            "sources": raw["sources"],
            "hitter_count": len(hitters),
            "pitcher_count": len(pitchers),
            "total_players": len(all_players),
            "classic_debates_count": len(debates),
            "hitter_weights": {
                "old_head": {k: w for k, w, _ in HITTER_OLD_HEAD_WEIGHTS},
                "nerd": {k: w for k, w, _ in HITTER_NERD_WEIGHTS},
            },
            "pitcher_weights": {
                "old_head": {k: w for k, w, _ in PITCHER_OLD_HEAD_WEIGHTS},
                "nerd": {k: w for k, w, _ in PITCHER_NERD_WEIGHTS},
            },
        },
        "highlights": {
            "top_old_head": [
                {"id": p["id"], "name": p["name"], "team": p["team_abbr"], "team_name": p["team"], "position": p["position"], "player_type": p["player_type"], "old_head_score": p["old_head_score"], "nerd_score": p["nerd_score"], "disagreement": p["disagreement"], "archetype": p["archetype"]}
                for p in top_old_head
            ],
            "top_nerd": [
                {"id": p["id"], "name": p["name"], "team": p["team_abbr"], "team_name": p["team"], "position": p["position"], "player_type": p["player_type"], "old_head_score": p["old_head_score"], "nerd_score": p["nerd_score"], "disagreement": p["disagreement"], "archetype": p["archetype"]}
                for p in top_nerd
            ],
            "most_overrated_by_old_heads": [
                {"id": p["id"], "name": p["name"], "team": p["team_abbr"], "team_name": p["team"], "position": p["position"], "player_type": p["player_type"], "old_head_score": p["old_head_score"], "nerd_score": p["nerd_score"], "disagreement": p["disagreement"], "archetype": p["archetype"]}
                for p in biggest_old_head_bias
            ],
            "most_worshipped_by_nerds": [
                {"id": p["id"], "name": p["name"], "team": p["team_abbr"], "team_name": p["team"], "position": p["position"], "player_type": p["player_type"], "old_head_score": p["old_head_score"], "nerd_score": p["nerd_score"], "disagreement": p["disagreement"], "archetype": p["archetype"]}
                for p in biggest_nerd_bias
            ],
        },
        "players": all_players,
        "classic_debates": debates,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    return output


if __name__ == "__main__":
    result = build_dataset(Path("data/raw_mlb_2026.json"), Path("docs/data/mlb_players.json"))
    m = result["meta"]
    print(f"Built docs/data/mlb_players.json: {m['hitter_count']} hitters + {m['pitcher_count']} pitchers = {m['total_players']} total ({m['season']} season)")
    print("\n--- TOP 5 OLD HEAD ---")
    for p in result["highlights"]["top_old_head"][:5]:
        print(f"  {p['name']} ({p['team']} {p['position']}): OH={p['old_head_score']} | Nerd={p['nerd_score']} | Diff={p['disagreement']:+.1f} [{p['archetype']}]")
    print("\n--- TOP 5 NERD BALL ---")
    for p in result["highlights"]["top_nerd"][:5]:
        print(f"  {p['name']} ({p['team']} {p['position']}): OH={p['old_head_score']} | Nerd={p['nerd_score']} | Diff={p['disagreement']:+.1f} [{p['archetype']}]")
    print("\n--- BIGGEST OLD HEAD BIAS (Old Heads love, Nerds fade) ---")
    for p in result["highlights"]["most_overrated_by_old_heads"][:6]:
        print(f"  {p['name']} ({p['team']} {p['position']}): OH={p['old_head_score']} | Nerd={p['nerd_score']} | Diff={p['disagreement']:+.1f} [{p['archetype']}]")
    print("\n--- BIGGEST NERD BIAS (Nerds worship, Old Heads sleep) ---")
    for p in result["highlights"]["most_worshipped_by_nerds"][:6]:
        print(f"  {p['name']} ({p['team']} {p['position']}): OH={p['old_head_score']} | Nerd={p['nerd_score']} | Diff={p['disagreement']:+.1f} [{p['archetype']}]")
    print("\n--- CLASSIC DEBATES ---")
    for d in result["classic_debates"]:
        p1, p2 = d["players"]
        print(f"  [{d['season']}] {p1['name']} (OH {p1['old_head_score']} / Nerd {p1['nerd_score']}) vs {p2['name']} (OH {p2['old_head_score']} / Nerd {p2['nerd_score']}) -> OH: {d['old_head_winner']} | Nerd: {d['nerd_winner']} | Split={d['split_verdict']}")
