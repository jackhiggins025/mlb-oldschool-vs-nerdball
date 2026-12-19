# ⚾ MLB Player True Value: Old People Way of Ball vs. Computer Nerd Ball

> **Back-of-the-baseball-card stats** (AVG, RBI, HR, Wins, ERA, Saves) vs. **Sabermetrics & Statcast** (xwOBA, Barrel%, Exit Velo, ISO, BB%, FIP, xERA, K-BB%) — powered by **real 2026 MLB Stats API & Baseball Savant data**.

[![CI](https://github.com/jackhiggins025/mlb-oldschool-vs-nerdball/actions/workflows/ci.yml/badge.svg)](https://github.com/jackhiggins025/mlb-oldschool-vs-nerdball/actions/workflows/ci.yml)

**Live Interactive App (GitHub Pages):** https://jackhiggins025.github.io/mlb-oldschool-vs-nerdball/

---

## What's Inside
- **392 Verified 2026 MLB Players** (`135` qualified hitters + `257` qualified starters & prominent relievers) merged from the official **MLB Stats API** (`statsapi.mlb.com`) and **Baseball Savant Statcast** (`baseballsavant.mlb.com`).
- **Live Philosophy Slider (0% → 100% Nerd)** that dynamically re-ranks every player in real time, from *1978 BBWAA Voter* to *Statcast Lab Rat*.
- **Interactive Scatter Plot** (Old Head Score vs. Computer Nerd Score) with quadrant labels, archetype coloring, and click-to-compare.
- **Biggest Disagreements Leaderboard** & **Head-to-Head Player Showdown**.
- **6 Classic Debates Showcase** scored with real historical MLB Stats API data (2017 Judge vs. Altuve, 2012 Miggy vs. Trout, 2018 deGrom vs. Scherzer, 2010 Felix vs. CC, 2016 Verlander vs. Porcello, 2023 Arraez vs. Schwarber).

---

## 2026 Standout Findings (Real Verified Data)

### 👴 Top 3 Old Head Favorites
| Player | Team/Pos | Old Head | Nerd | Diff | Key 2026 Line | Archetype |
|---|---|---:|---:|---:|---|---|
| **Jacob Misiorowski** | MIL SP | **90.2** | 91.9 | +1.7 | 16-5, 1.80 ERA, 2.22 FIP, 2.13 xERA, 31.3% K-BB | Unanimous Superstar |
| **Cristopher Sánchez** | PHI SP | **89.7** | 71.7 | -18.0 | 18-7, 2.91 ERA, 2.85 FIP, 3.39 xERA | Old Head Folk Hero |
| **Pete Crow-Armstrong** | CHC CF | **88.3** | 82.0 | -6.3 | .280 AVG, 45 HR, 107 RBI, .372 OBP, .374 xwOBA | Unanimous Superstar |

### 🤓 Top 3 Computer Nerd Darlings
| Player | Team/Pos | Nerd | Old Head | Diff | Key 2026 Line | Archetype |
|---|---|---:|---:|---:|---|---|
| **Mason Miller** | SD RP | **96.5** | 81.8 | +14.7 | 5-2, 38 SV, 1.67 ERA, 1.22 FIP, 1.70 xERA, 37.9% K-BB | Statcast Darling |
| **Yordan Alvarez** | HOU DH | **95.4** | 87.8 | +7.6 | .316 AVG, 42 HR, 106 RBI, .432 OBP, .442 xwOBA, 15.9% Brl | Unanimous Superstar |
| **Jhoan Duran** | PHI RP | **93.6** | 69.1 | +24.5 | 2-6, 33 SV, 1.82 ERA, 1.46 FIP, 2.06 xERA, 31.4% K-BB | Statcast Darling |

### 🔥 Biggest Disagreements (`Nerd Score - Old Head Score`)
- **Most Overrated by Old Heads (Pitchers):**
  - **Robbie Ray** (SD SP): OH `70.8` vs. Nerd `24.6` (**-46.2**) — 13-8, 3.59 ERA masking a 4.74 FIP, 4.82 xERA, and 8.0% K-BB.
  - **Eduardo Rodriguez** (ARI SP): OH `82.5` vs. Nerd `38.3` (**-44.2**) — 16-7, 2.89 ERA vs. 3.94 FIP and 4.30 xERA.
- **Most Overrated by Old Heads (Hitters):**
  - **Chandler Simpson** (TB LF): OH `51.5` vs. Nerd `16.0` (**-35.5**) — .306 AVG with 0 HR, .263 xwOBA, and 0.0% Barrel% (*Empty Batting Average*).
- **Most Worshipped by Nerds:**
  - **Brandyn Garcia** (ARI RP): OH `38.1` vs. Nerd `87.7` (**+49.6**) — 0-1 record, 5 SV, yet 1.93 ERA, 2.11 xERA, 25.5% K-BB.
  - **Munetaka Murakami** (CWS 1B): OH `32.9` vs. Nerd `76.7` (**+43.8**) — .207 AVG hides 35 HR, .347 OBP, .351 xwOBA, and 20.5% Barrel% (*Three True Outcomes Demon*).
  - **Mike Trout** (LAA CF): OH `36.3` vs. Nerd `77.5` (**+41.2**) — .242 AVG, 54 RBI, yet .382 OBP, .381 xwOBA, 16.0% Barrel%.

### 🏛️ Classic Debates Verdict (5 of 6 Split!)
- **2017 AL MVP**: Old Head picks **Jose Altuve** (89.1 vs. 87.6) · Nerd picks **Aaron Judge** (96.4 vs. 88.1)
- **2018 NL Cy Young**: Old Head picks **Max Scherzer** (92.0 vs. 84.1) · Nerd picks **Jacob deGrom** (90.4 vs. 86.4)
- **2010 AL Cy Young**: Old Head picks **CC Sabathia** (92.3 vs. 86.9) · Nerd picks **Félix Hernández** (67.1 vs. 51.3)
- **2016 AL Cy Young**: Old Head picks **Rick Porcello** (92.5 vs. 88.1) · Nerd picks **Justin Verlander** (67.5 vs. 62.5)
- **2023 Contact vs. TTO**: Old Head picks **Luis Arraez** (76.6 vs. 53.6) · Nerd picks **Kyle Schwarber** (72.0 vs. 69.2)

---

## How the Scoring Engine Works
Every player metric is z-scored across the 2026 player pool, combined via philosophy weights, and mapped through a smooth logistic curve onto a **0–100 scale**:
- **Hitters — Old Head**: AVG (28%), RBI (24%), HR (16%), Hits (14%), Runs (10%), SB (8%)
- **Hitters — Computer Nerd**: xwOBA (24%), wOBA (18%), OBP (15%), ISO (13%), BB% (10%), Barrel% (9%), Avg Exit Velo (6%), K% inverted (5%)
- **Pitchers — Old Head**: Decisions `W + 0.45×SV` (30%), ERA inverted (30%), Wins (16%), IP (12%), SO (8%), CG (4%)
- **Pitchers — Computer Nerd**: FIP inverted (28%), K-BB% (22%), xERA inverted (20%), WHIP inverted (12%), K/9 (10%), HR/9 inverted (8%)

## Quick Start
```bash
# 1. Refresh live data from MLB Stats API + Baseball Savant
python3 src/fetch_data.py

# 2. Recompute Old Head vs. Nerd scores & export docs/data/mlb_players.json
python3 src/scoring.py

# 3. Run unit & data integrity tests
pytest -v

# 4. Preview the interactive web app locally
python3 -m http.server 8000 --directory docs
```
