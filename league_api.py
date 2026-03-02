import requests
import pandas as pd
import time
import json
import os

# ----------------------
# CONFIGURATION
# ----------------------
API_KEY = "API_KEY"  # Insert valid API key here
BASE_URL = "https://na1.api.riotgames.com"
MATCH_BASE_URL = "https://americas.api.riotgames.com"
QUEUE_ID = 420  # Ranked Solo/Duo

brackets = {
    "Low": ["IRON", "BRONZE", "SILVER"],
    "Mid": ["GOLD", "PLATINUM", "EMERALD"],
    "High": ["DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER"]
}

SUMMONER_SAMPLE_SIZE = 5
MATCHES_PER_SUMMONER = 10

# ----------------------
# HELPER FUNCTIONS
# ----------------------
def riot_api_get(url, params=None):
    if params is None:
        params = {}
    headers = {"X-Riot-Token": API_KEY}
    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code != 200:
            print(f"Error {response.status_code} for URL: {url}")
            return None
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        return None

def get_league_entries(queue, tier, division):
    url = f"{BASE_URL}/lol/league/v4/entries/{queue}/{tier}/{division}"
    return riot_api_get(url) or []

def get_summoner_by_id(summonerId):
    url = f"{BASE_URL}/lol/summoner/v4/summoners/{summonerId}"
    return riot_api_get(url)

def get_match_ids_by_puuid(puuid, count=MATCHES_PER_SUMMONER):
    url = f"{MATCH_BASE_URL}/lol/match/v5/matches/by-puuid/{puuid}/ids"
    params = {"queue": QUEUE_ID, "count": count}
    return riot_api_get(url, params)

def get_match_timeline(match_id):
    url = f"{MATCH_BASE_URL}/lol/match/v5/matches/{match_id}/timeline"
    return riot_api_get(url)

# ----------------------
# DATA COLLECTION
# ----------------------
dragon_data = []
death_data = []

try:
    for bracket_name, tiers in brackets.items():
        for tier in tiers:
            for division in ["I", "II", "III", "IV"]:
                print(f"Collecting data for {bracket_name} bracket: {tier} {division}")
                entries = get_league_entries("RANKED_SOLO_5x5", tier, division)
                sampled_entries = entries[:SUMMONER_SAMPLE_SIZE]
                for entry in sampled_entries:
                    summonerId = entry.get("summonerId")
                    summoner_data = get_summoner_by_id(summonerId)
                    if not summoner_data:
                        continue
                    puuid = summoner_data.get("puuid")
                    if not puuid:
                        continue

                    match_ids = get_match_ids_by_puuid(puuid)
                    if not match_ids:
                        continue

                    for match_id in match_ids:
                        time.sleep(1.5)  # Slightly increased to avoid rate limit
                        try:
                            timeline = get_match_timeline(match_id)
                            if not timeline or "info" not in timeline:
                                continue
                            frames = timeline["info"].get("frames", [])
                            dragon_kill_count = 0
                            baron_kill_count = 0

                            for frame in frames:
                                for event in frame.get("events", []):
                                    if event.get("type") == "ELITE_MONSTER_KILL":
                                        monster_type = event.get("monsterType")
                                        if monster_type == "DRAGON":
                                            dragon_kill_count += 1
                                        elif monster_type == "BARON_NASHOR":
                                            baron_kill_count += 1
                                    elif event.get("type") == "CHAMPION_KILL":
                                        pos = event.get("position")
                                        if pos:
                                            death_data.append({
                                                "matchId": match_id,
                                                "bracket": bracket_name,
                                                "tier": tier,
                                                "division": division,
                                                "timestamp": event.get("timestamp"),
                                                "x": pos.get("x"),
                                                "y": pos.get("y")
                                            })

                            dragon_data.append({
                                "matchId": match_id,
                                "bracket": bracket_name,
                                "tier": tier,
                                "division": division,
                                "dragonKills": dragon_kill_count,
                                "baronKills": baron_kill_count
                            })

                        except Exception as e:
                            print(f"Error retrieving timeline for match {match_id}: {e}")

except Exception as e:
    print(f"Fatal error occurred: {e}")

finally:
    # Combine with existing CSVs if they exist
    if os.path.exists("dragon_baron_kills_by_match.csv"):
        old_dragon = pd.read_csv("dragon_baron_kills_by_match.csv")
        dragon_df = pd.concat([old_dragon, pd.DataFrame(dragon_data)], ignore_index=True).drop_duplicates()
    else:
        dragon_df = pd.DataFrame(dragon_data)

    if os.path.exists("death_events.csv"):
        old_deaths = pd.read_csv("death_events.csv")
        death_df = pd.concat([old_deaths, pd.DataFrame(death_data)], ignore_index=True).drop_duplicates()
    else:
        death_df = pd.DataFrame(death_data)

    dragon_df.to_csv("dragon_baron_kills_by_match.csv", index=False)
    death_df.to_csv("death_events.csv", index=False)

    print(f"Collected {len(dragon_df)} total dragon+baron data rows")
    print(f"Collected {len(death_df)} total death event rows")
    print("Data collection complete. Files saved.")
