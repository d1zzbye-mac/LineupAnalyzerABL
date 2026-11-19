import requests as req
import json

'''Дополняет словарь `players` записями о данных игроков типа `id: (name, surname)` для команды в заданном турнире'''
def GetTournamentPlayers(
        base_url: str,
        tournament_team_id: int,
        players: dict[int: set[str, str]]) -> None:
    url = f"{base_url}/tournament_team/{tournament_team_id}/users/"

    response = req.get(
        url,
        params={"include": "field_values"},
        headers={
            "Accept": "application/json",
            "x-app-name": "abl",
            "x-league-id": "2",
            "Origin": "https://ablforpeople.com",
            "Referer": "https://ablforpeople.com/",
        },
        timeout=15,
    )

    response.raise_for_status()
    result = response.json()

    tmp = {
        int(x["team_user"]["user"]["id"]): (x["team_user"]["user"]["first_name"],x["team_user"]["user"]["last_name"] )
        for x in result
    }
    players.update(tmp)


def GetTournamentAndTeamIds(
        base_url: str,
        team_id: int,
        season_count: int
        ) -> tuple[dict[int: list[int]], dict[int: list[int]]]:
    if season_count is None:
        season_count = 2

    url = f"{base_url}/public_team/{team_id}/tournament_teams/"

    response = req.get(
        url,
        params={"league_id": 2},
        headers={
            "Accept": "application/json",
            "x-app-name": "abl",
            "x-league-id": "2",
            "Origin": "https://ablforpeople.com",
            "Referer": "https://ablforpeople.com/",
        },
        timeout=15,
    )

    response.raise_for_status()
    result = response.json()
    
    season_ids = sorted(
        {int(x["tournament"]["season"]["id"]) for x in result},
        reverse=True
    )[:season_count]

    tournament_ids = dict()
    tournament_team_ids = dict()
    for season_id in season_ids:
        tournament_ids[season_id] = [
            int(x["id"])
            for x in result
            if int(x["tournament"]["season"]["id"]) == season_id
        ]
        tournament_team_ids[season_id] = [
            int(x["tournament"]["id"])
            for x in result
            if int(x["tournament"]["season"]["id"]) == season_id
        ]
    return tournament_ids, tournament_team_ids

'''Возвращает отсортированный список идентификаторов завершённых игр команды в заданном турнире'''
def GetGameIds(
        base_url: str, 
        season_id: int, 
        tournament_id: int, 
        team_id: int
        ) -> list[int]:
    url = f"{base_url}/tournament_season/{season_id}/games/"

    response = req.get(
        url,
        params={"page": 1,
                "size": 1000,
                "tournament_ids": tournament_id,
                "team_id": team_id},
        headers={
            "Accept": "application/json",
            "x-app-name": "abl",
            "x-league-id": "2",
            "Origin": "https://ablforpeople.com",
            "Referer": "https://ablforpeople.com/",
        },
        timeout=15,
    )
    response.raise_for_status()
    
    result = response.json()
    return sorted([x["id"] for x in result if x["status"] == "closed"])

'''Возвращает json-объект с событиями заданной игры'''
def ReadGameLogs(base_url: str, game_id: int) -> json:
    url = f"{base_url}/tournament_basketball_game/{game_id}/logs/"

    response = req.get(
        url,
        headers={
            "Accept": "application/json",
            "x-app-name": "abl",
            "x-league-id": "2",
            "Origin": "https://ablforpeople.com",
            "Referer": "https://ablforpeople.com/",
        },
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


'''Возвращает словарь с идентификаторами игроков определённой команды в заданной игре'''
def GetPlayerInGameIds(base_url: str, game_id: int, team_id: int) -> dict[int: int]:
    url = f"{base_url}/tournament_game/{game_id}/users/"

    response = req.get(
        url,
        headers={
            "Accept": "application/json",
            "x-app-name": "abl",
            "x-league-id": "2",
            "Origin": "https://ablforpeople.com",
            "Referer": "https://ablforpeople.com/",
        },
        timeout=15,
    )
    response.raise_for_status()

    player_ids = {
        int(x["id"]): int(x["team_user"]["user"]["id"])
        for x in response.json()
        if x["team_user"]["team_id"] == team_id
    }
    return player_ids
