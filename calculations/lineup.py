from collections import Counter, defaultdict

from api.cache import FORMULA_VERSION, cached
from api.calls import game_data, get_player_in_game_ids

POINTS = {"free_throw_made": 1, "two_point_made": 2, "three_point_made": 3}
POSITION_EVENTS = {
    "offensive_rebound": "trb", "defensive_rebound": "trb", "assist": "ast",
    "steal": "stl", "block": "blk", "personal_foul": "pf",
}


def chronological(logs):
    # Сортировка событий по периоду и времени игры
    # При совпадении времени порядок бросков и замен определяется идентификатором события
    return sorted(reversed(logs), key=lambda e: (int(e["period"]), int(e["time"]), int(e.get("id") or 0)))


def starting_players(events, ids):
    starters = []
    for e in events:
        actor = int(e.get("game_user_id") or 0)
        if e["log_type"] == "enter_game" and actor in ids and actor not in starters:
            starters.append(actor)
            if len(starters) == 5:
                break
    return starters


class LineupDataError(ValueError):
    """Ошибка при восстановлении пятёрок по протоколу игры"""


def lineup_game(base_url, game_id, team_id):
    data = game_data(base_url, game_id)
    ids = get_player_in_game_ids(base_url, game_id, team_id)
    events = chronological(data["logs"])
    # Длительность четверти — 12 минут, овертайма — 5 минут
    periods = max(4, max((int(e["period"]) for e in events), default=4))
    regulation = 720
    duration = 4 * regulation + (periods - 4) * 300
    starters = []
    active = set()
    totals = defaultdict(lambda: [0, 0])
    on_court = defaultdict(Counter)
    individual = defaultdict(Counter)
    last = 0
    skipped_points = 0

    for event in events:
        period, time = int(event["period"]), int(event["time"])
        now = min(period - 1, 4) * regulation + max(period - 5, 0) * 300 + time
        if time < 0 or time > (regulation if period <= 4 else 300) or not last <= now <= duration:
            raise LineupDataError(f"Матч {game_id}: событие за пределами игрового периода")
        lineup = tuple(sorted(ids[p] for p in active)) if len(active) == 5 else ()
        if lineup and now > last:
            totals[lineup][1] += now - last
        last = now

        kind = event["log_type"]
        actor = int(event.get("game_user_id") or 0)
        own = actor in ids if actor else str(event.get("team_id")) == str(team_id)
        if actor in ids and kind == "enter_game":
            active.add(actor)
            if not starters and len(active) == 5 and period == 1 and time == 0:
                starters = sorted(ids[p] for p in active)
        elif actor in ids and kind == "exit_game":
            active.discard(actor)
        elif kind in POINTS:
            points = POINTS[kind] * (1 if own else -1)
            if lineup:
                totals[lineup][0] += points
            else:
                skipped_points += points
        elif lineup and own and kind in POSITION_EVENTS:
            if actor in active:
                individual[ids[actor]][POSITION_EVENTS[kind]] += 1
            for player in lineup:
                on_court[player][POSITION_EVENTS[kind]] += 1
    if len(active) == 5 and duration > last:
        totals[tuple(sorted(ids[p] for p in active))][1] += duration - last
    sides = {int(r["team_id"]): int(r["points"]) for r in data["teams"].values()
             if isinstance(r, dict) and "team_id" in r}
    opponent, = sides.keys() - {team_id}
    if skipped_points + sum(diff for diff, _ in totals.values()) != sides[team_id] - sides[opponent]:
        raise LineupDataError(f"Матч {game_id}: сумма +/- пятёрок расходится с итоговым счётом")
    return {"starters": starters,
            "on_court": dict(on_court), "individual": dict(individual),
            "lineups": [[list(key), diff, seconds] for key, (diff, seconds) in totals.items()]}


def game_lineups(base_url, game_id, team_id):
    return cached((base_url, "lineups", FORMULA_VERSION, game_id, team_id),
                  lambda: lineup_game(base_url, game_id, team_id))


def create_lineup_chart(base_url, game_ids, team_id, lineups):
    for game_id in dict.fromkeys(game_ids):
        for players, diff, seconds in game_lineups(base_url, game_id, team_id)["lineups"]:
            row = lineups.setdefault(tuple(players), [0, 0])
            row[0] += diff
            row[1] += seconds
