from functools import lru_cache
import requests
from api.cache import cached, missing_games, week_start


def fetch(base_url, path, **params):
    response = requests.get(f"{base_url}/{path}/", params=params, timeout=15, headers={
        "Accept": "application/json", "x-app-name": "abl", "x-league-id": "2",
        "Origin": "https://ablforpeople.com", "Referer": "https://ablforpeople.com/",
    })
    response.raise_for_status()
    return response.json()


def get_tournament_players(base_url, tournament_team_id, players):
    path = f"tournament_team/{tournament_team_id}/users"
    rows = cached((base_url, path), lambda: fetch(base_url, path, include="field_values"), week_start())
    for row in rows:
        user = row["team_user"]["user"]
        players[int(user["id"])] = (user["first_name"], user["last_name"])


def get_team_entries(base_url, team_id):
    path = f"public_team/{team_id}/tournament_teams"
    return cached((base_url, path), lambda: fetch(base_url, path, league_id=2), week_start())


def get_tournament_and_team_ids(base_url, team_id, season_count):
    rows = get_team_entries(base_url, team_id)
    seasons = sorted({int(x["tournament"]["season"]["id"]) for x in rows}, reverse=True)
    team_entries, tournaments = {}, {}
    for season in seasons[:2 if season_count is None else season_count]:
        entries = [r for r in rows if int(r["tournament"]["season"]["id"]) == season]
        team_entries[season] = [int(r["id"]) for r in entries]
        tournaments[season] = sorted({int(r["tournament"]["id"]) for r in entries})
    return team_entries, tournaments


@lru_cache(maxsize=2)
def game_data(base_url, game_id):
    def download():
        path = f"tournament_basketball_game/{game_id}"
        return {
            "logs": fetch(base_url, path + "/logs"),
            "users": fetch(base_url, f"tournament_game/{game_id}/users"),
            "teams": fetch(base_url, path + "/team_statistic"),
            "players": fetch(base_url, path + "/user_statistic"),
        }

    return cached((base_url, "game", game_id), download)


def get_game_ids(base_url, season_id, tournament_id, team_id):
    def refresh():
        seen, closed = set(), set()
        page = 1
        while True:
            rows = fetch(base_url, f"tournament_season/{season_id}/games", page=page,
                         size=1000, tournament_ids=tournament_id, team_id=team_id)
            ids = {int(r["id"]) for r in rows}
            if rows and ids <= seen:
                raise ValueError(f"MTGame повторил страницу {page}")
            seen.update(ids)
            closed.update(int(r["id"]) for r in rows if r["status"] == "closed")
            if len(rows) < 1000:
                break
            page += 1
        for game_id in missing_games(base_url, sorted(closed)):
            game_data(base_url, game_id)
        return sorted(closed)

    return cached((base_url, "schedule", season_id, tournament_id, team_id), refresh, week_start())


def read_game_logs(base_url, game_id):
    return game_data(base_url, game_id)["logs"]


def get_player_in_game_ids(base_url, game_id, team_id):
    return {int(r["id"]): int(r["team_user"]["user"]["id"])
            for r in game_data(base_url, game_id)["users"] if int(r["team_user"]["team_id"]) == team_id}


def team_schedules_and_players(base_url, team_ids, season_count):
    schedules, players = {}, {}
    for team in team_ids:
        entries, tournaments = get_tournament_and_team_ids(base_url, team, season_count)
        schedules[team] = {}
        for season, tournament_ids in tournaments.items():
            games = set()
            for tournament in tournament_ids:
                games.update(get_game_ids(base_url, season, tournament, team))
            schedules[team][season] = sorted(games)
            for entry in entries[season]:
                get_tournament_players(base_url, entry, players)
    return schedules, players


def complete_player_names(base_url, game_ids, player_ids, players):
    missing = set(player_ids) - players.keys()
    for game in game_ids:
        if not missing:
            break
        for row in game_data(base_url, game)["users"]:
            user = row["team_user"]["user"]
            player = int(user["id"])
            if player in missing and (user.get("first_name") or user.get("last_name")):
                players[player] = (user.get("first_name") or "", user.get("last_name") or "")
                missing.remove(player)
