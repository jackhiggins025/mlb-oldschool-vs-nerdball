"""Unit and integration tests for the MLB Old Head vs. Computer Nerd scoring engine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.fetch_data import parse_ip
from src.scoring import (
    blend_score,
    compute_hitter_derived,
    compute_pitcher_derived,
    score_hitters,
    score_pitchers,
    tag_archetype,
)


def test_parse_ip_conversions():
    assert parse_ip("200.0") == pytest.approx(200.0)
    assert parse_ip("192.1") == pytest.approx(192 + 1 / 3)
    assert parse_ip("192.2") == pytest.approx(192 + 2 / 3)
    assert parse_ip("0.0") == 0.0
    assert parse_ip(None) == 0.0


def test_compute_hitter_derived_metrics():
    sample = {
        "id": 1,
        "name": "Slugger Test",
        "team": "New York Yankees",
        "position": "RF",
        "player_type": "hitter",
        "pa": 650,
        "ab": 520,
        "hits": 140,
        "singles": 65,
        "doubles": 30,
        "triples": 0,
        "hr": 45,
        "rbi": 115,
        "runs": 110,
        "sb": 5,
        "bb": 115,
        "ibb": 10,
        "hbp": 8,
        "sf": 7,
        "so": 160,
        "avg": 0.269,
        "obp": 0.405,
        "slg": 0.587,
        "ops": 0.992,
        "xwoba": 0.435,
        "barrel_pct": 18.5,
        "avg_ev": 94.2,
    }
    derived = compute_hitter_derived(sample)
    assert derived["iso"] == pytest.approx(0.318, abs=0.002)
    assert derived["bb_pct"] == pytest.approx(17.7, abs=0.2)
    assert derived["k_pct"] == pytest.approx(24.6, abs=0.2)
    assert 0.390 <= derived["woba"] <= 0.440
    assert derived["xwoba"] == pytest.approx(0.435)
    assert derived["wrc_plus"] > 150
    assert derived["has_statcast"] is True


def test_compute_pitcher_derived_metrics():
    sample = {
        "id": 2,
        "name": "Ace Test",
        "team": "New York Mets",
        "position": "SP",
        "player_type": "pitcher",
        "ip": 200.0,
        "bf": 780,
        "so": 250,
        "bb": 40,
        "hbp": 5,
        "hr_allowed": 12,
        "wins": 10,
        "saves": 0,
        "era": 2.10,
        "whip": 0.92,
        "cg": 1,
        "xera": 2.35,
    }
    derived = compute_pitcher_derived(sample)
    # FIP = ((13*12 + 3*45 - 2*250) / 200) + 3.15 = ((156 + 135 - 500) / 200) + 3.15 = 2.105
    assert derived["fip"] == pytest.approx(2.11, abs=0.02)
    assert derived["k_per_9"] == pytest.approx(11.25, abs=0.01)
    assert derived["bb_per_9"] == pytest.approx(1.80, abs=0.01)
    assert derived["k_minus_bb_pct"] == pytest.approx(26.9, abs=0.2)
    assert derived["fip_run_value"] > 40.0


def test_blend_score_endpoints_and_clamping():
    assert blend_score(80.0, 40.0, 0.0) == 80.0
    assert blend_score(80.0, 40.0, 1.0) == 40.0
    assert blend_score(80.0, 40.0, 0.5) == 60.0
    assert blend_score(80.0, 40.0, -0.5) == 80.0
    assert blend_score(80.0, 40.0, 1.5) == 40.0


def test_scoring_separates_contact_hitter_and_tto_hitter():
    contact = {
        "id": 10, "name": "Slap Singles", "team": "Miami Marlins", "position": "2B", "player_type": "hitter",
        "pa": 620, "ab": 580, "hits": 195, "singles": 165, "doubles": 24, "triples": 2, "hr": 4,
        "rbi": 75, "runs": 85, "sb": 15, "bb": 25, "ibb": 1, "hbp": 5, "sf": 4, "so": 35,
        "avg": 0.336, "obp": 0.365, "slg": 0.405, "ops": 0.770, "xwoba": 0.315, "barrel_pct": 2.5, "avg_ev": 86.0,
    }
    tto = {
        "id": 11, "name": "Walks And Bombs", "team": "Philadelphia Phillies", "position": "DH", "player_type": "hitter",
        "pa": 660, "ab": 530, "hits": 112, "singles": 46, "doubles": 20, "triples": 0, "hr": 46,
        "rbi": 92, "runs": 98, "sb": 1, "bb": 120, "ibb": 4, "hbp": 6, "sf": 4, "so": 195,
        "avg": 0.211, "obp": 0.361, "slg": 0.509, "ops": 0.870, "xwoba": 0.388, "barrel_pct": 16.5, "avg_ev": 93.4,
    }
    avg_guy = {
        "id": 12, "name": "League Average", "team": "Kansas City Royals", "position": "CF", "player_type": "hitter",
        "pa": 600, "ab": 540, "hits": 135, "singles": 85, "doubles": 28, "triples": 2, "hr": 20,
        "rbi": 70, "runs": 72, "sb": 10, "bb": 50, "ibb": 2, "hbp": 5, "sf": 5, "so": 135,
        "avg": 0.250, "obp": 0.317, "slg": 0.420, "ops": 0.737, "xwoba": 0.320, "barrel_pct": 8.0, "avg_ev": 89.0,
    }
    scored, _ = score_hitters([contact, tto, avg_guy])
    by_name = {p["name"]: p for p in scored}
    assert by_name["Slap Singles"]["old_head_score"] > by_name["Walks And Bombs"]["old_head_score"]
    assert by_name["Walks And Bombs"]["nerd_score"] > by_name["Slap Singles"]["nerd_score"]
    assert by_name["Walks And Bombs"]["disagreement"] > 0
    assert by_name["Slap Singles"]["disagreement"] < 0


def test_archetype_tagging():
    assert tag_archetype({"player_type": "hitter", "old_head_score": 88, "nerd_score": 92, "disagreement": 4.0}) == "Unanimous Superstar"
    assert tag_archetype({"player_type": "hitter", "old_head_score": 72, "nerd_score": 52, "disagreement": -20.0, "avg": 0.312, "iso": 0.095}) == "Empty Batting Average"
    assert tag_archetype({"player_type": "hitter", "old_head_score": 45, "nerd_score": 74, "disagreement": 29.0, "avg": 0.215, "bb_pct": 15.2, "hr": 38}) == "Three True Outcomes Demon"
    assert tag_archetype({"player_type": "pitcher", "position": "SP", "old_head_score": 55, "nerd_score": 78, "disagreement": 23.0, "wins": 8, "saves": 0}) == "Wins-Are-A-Team-Stat Victim"
    assert tag_archetype({"player_type": "pitcher", "position": "RP", "old_head_score": 48, "nerd_score": 80, "disagreement": 32.0, "wins": 3, "saves": 1}) == "Statcast Darling"


def test_exported_dataset_integrity():
    path = Path("docs/data/mlb_players.json")
    assert path.exists(), "Run src/scoring.py to generate docs/data/mlb_players.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["meta"]["season"] == 2026
    assert data["meta"]["hitter_count"] >= 100
    assert data["meta"]["pitcher_count"] >= 100
    assert len(data["classic_debates"]) == 6
    for p in data["players"]:
        assert 0.0 <= p["old_head_score"] <= 100.0
        assert 0.0 <= p["nerd_score"] <= 100.0
        assert p["disagreement"] == pytest.approx(round(p["nerd_score"] - p["old_head_score"], 1))
        assert p["archetype"]
