# lol-api-objectives-deaths
Python pipeline that samples Ranked Solo/Duo players by tier/division via Riot’s League-V4, fetches recent match IDs via Match-V5, parses Match-V5 timelines to extract Dragon/Baron kills and player x/y death coordinates, and writes two analysis-ready CSVs

# League of Legends Ranked Objective & Death Event Dataset (Riot API)

The script samples active ranked players across ELO brackets (Low / Mid / High), pulls recent match IDs from each player, then parses each match timeline to extract:
- **Objective control per match** (Dragon kills, Baron Nashor kills)
- **All champion death locations** (x/y map coordinates + timestamp)

These datasets were created to support Tableau-based visual analytics such as death patterns and objective trends by ELO Bracket.

---

## What the Script Produces

### 1) `dragon_baron_kills_by_match.csv`
**Unit of analysis:** one row per match  
Contains per-match objective counts for Dragons and Barons.

**Columns**
- `matchId` — Riot match ID (e.g., `NA1_##########`)
- `bracket` — `Low`, `Mid`, `High`
- `tier` — Riot tier label (e.g., `SILVER`, `PLATINUM`, `DIAMOND`)
- `division` — `I`, `II`, `III`, `IV`
- `dragonKills` — total Dragon kills in the match
- `baronKills` — total Baron Nashor kills in the match

### 2) `death_events.csv`
**Unit of analysis:** one row per champion death event  
Contains every `CHAMPION_KILL` event’s map position and timestamp.

**Columns**
- `matchId`
- `bracket`
- `tier`
- `division`
- `timestamp` — milliseconds since match start
- `x`, `y` — Summoner’s Rift map coordinates from the Riot timeline event payload

> Note: `x`/`y` are in-game coordinate units used by Riot’s timeline API that represent locations on the Summoner’s Rift coordinate plane.

---

## How It Works (High-Level)

1. **Select ranked player entries**
   - Queries League-V4 entries by `tier` + `division` for Ranked Solo/Duo (`RANKED_SOLO_5x5`)
2. **Resolve player PUUID**
   - Uses Summoner-V4 to convert `summonerId → puuid`
3. **Pull recent ranked match IDs**
   - Uses Match-V5 to fetch match IDs for `queue=420`
4. **Parse match timeline**
   - Uses Match-V5 timeline frames/events to count:
     - `ELITE_MONSTER_KILL` where `monsterType == DRAGON`
     - `ELITE_MONSTER_KILL` where `monsterType == BARON_NASHOR`
   - Extracts all `CHAMPION_KILL` events with `position (x,y)` and `timestamp`
5. **Write/append CSV outputs**
   - Appends to existing CSVs when they exist and removes duplicate rows

---

## ELO Brackets Used

The script groups tiers into three brackets:

- **Low ELO:** Iron, Bronze, Silver  
- **Mid ELO:** Gold, Platinum, Emerald  
- **High ELO:** Diamond *(and optionally Master / Grandmaster / Challenger depending on API availability)*
---

## Run Instructions
**Enter your API key:**
(API_KEY = "YOUR_KEY_HERE")

**Run:**
Enter "python league_api.py" in the terminal

**Outputs will be created in the same folder as the script:**
dragon_baron_kills_by_match.csv
death_events.csv

**Configuration Options (Adjust Sampling)**
Inside the script, you can adjust these values:
SUMMONER_SAMPLE_SIZE — how many player entries to sample per tier+division
MATCHES_PER_SUMMONER — how many recent ranked matches to pull per player
time.sleep(...) — delay between timeline calls to reduce rate-limit/timeouts
---

### Prerequisites
- Python 3.10+ recommended
- Libraries: `requests`, `pandas`

Install libraries if needed:
```bash
pip install requests pandas
