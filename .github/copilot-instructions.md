# GitHub Copilot Instructions — MLB Old Head vs. Computer Nerd Ball

## Project Overview
This repository compares two philosophies of evaluating MLB players using **real MLB Stats API** and **Baseball Savant Statcast** data:
- **Old People Way of Ball (Old Head Score, 0–100)**: Back-of-the-baseball-card stats (AVG, RBI, HR, Hits, Runs, SB for hitters; Wins, ERA, Saves, IP, SO, CG for pitchers).
- **Computer Nerd Ball (Nerd Score, 0–100)**: Sabermetrics & Statcast (xwOBA, wOBA, OBP, ISO, BB%, K%, Barrel%, Exit Velocity for hitters; FIP, xERA, K-BB%, WHIP, K/9, HR/9 for pitchers).

## Architecture
- `src/fetch_data.py` — Standard-library Python fetcher for `statsapi.mlb.com` and `baseballsavant.mlb.com`. Zero third-party runtime dependencies.
- `src/scoring.py` — Pure calculation engine computing derived metrics, z-score logistic 0–100 scales, Disagreement Index (`nerd_score - old_head_score`), archetypes, and Classic Debates, exporting `docs/data/mlb_players.json`.
- `tests/test_scoring.py` — `pytest` suite validating formulas, archetypes, blending, and exported JSON integrity.
- `docs/` — Static GitHub Pages web app (`index.html`, `styles.css`, `app.js`, `data/mlb_players.json`) powered by Chart.js.

## Coding Conventions
- Never invent or mock MLB player stats in `docs/data/mlb_players.json`; all data must come from verified API fetches via `src/fetch_data.py`.
- Keep `src/` dependency-free (Python 3.10+ standard library only) so CI and local refreshes run anywhere.
- Whenever scoring weights or archetypes change in `src/scoring.py`, regenerate `docs/data/mlb_players.json` and run `pytest -v`.
- Keep the frontend in `docs/` buildless (vanilla ES6 + Chart.js CDN) so GitHub Pages deploys directly from `docs/`.
