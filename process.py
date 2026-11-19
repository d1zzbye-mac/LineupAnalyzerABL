from api_calls import *

'''Дополняет словарь `lineups` записями типа `set(id): [plus_minus, seconds_played]` для заданной команды'''
def CreateLineupChart(
    base_url: str,
    game_ids: list[int],
    team_id: int,
    lineups: dict[tuple[int, ...], list[int]]
):
    shot_value = {
        "free_throw_made": 1,
        "two_point_made": 2,
        "three_point_made": 3,
    }

    for game_id in game_ids:
        logs_json = ReadGameLogs(base_url, game_id)  # Получение событий игры
        player_ids = GetPlayerInGameIds(  # Получение словаря идентификаторов игроков
            base_url, game_id, team_id
        )
        game_player_ids = player_ids.keys()  # Получение идентификаторов игроков в игре

        timetable = [  # Формирование упорядоченного отфильтрованного списка событий (в порядке наступления в игре)
            (
                int(x["game_user_id"]),
                x["log_type"],
                int(x["time"]),
                int(x["period"])
            )
            for x in logs_json
            if (x["log_type"] in ("enter_game", "exit_game") and x["game_user_id"] in game_player_ids)
            or x["log_type"] in shot_value
        ][::-1]

        current_lineup = set(  # Составление текущей пятёрки игроков на площадке
            player_ids[event[0]] for event in timetable[:5]
        )

        last_time = timetable[4][2]  # Время последней замены
        last_period = timetable[4][3]  # Четверть последней замены

        plus_minus = 0  # Накопительная переменная подсчёта плюс-минуса
        substitution_in_progress = False  # Флаг замены в составе

        def save_lineup(elapsed: int):
            if len(current_lineup) != 5:
                return
            key = tuple(sorted(current_lineup))
            if key not in lineups:
                lineups[key] = [0, 0]

            lineups[key][0] += plus_minus
            lineups[key][1] += elapsed

        for player_id, event_type, time, period in timetable[5:]:  # Игнорируем события выставления стартового состава
            if event_type in shot_value:  # Обработка попадания (для игроков обеих команд)
                points = shot_value[event_type]
                if player_id in game_player_ids:
                    plus_minus += points
                else:
                    plus_minus -= points
            elif event_type in ("exit_game", "enter_game"):  # Обработка замены
                if not substitution_in_progress:
                    elapsed = (
                        (period - last_period) * 720
                        + time - last_time
                    )
                    save_lineup(elapsed)

                    plus_minus = 0
                    last_time = time
                    last_period = period

                    substitution_in_progress = True

                if event_type == "exit_game":  # Изменяем состав
                    current_lineup.discard(player_ids[player_id])
                else:
                    current_lineup.add(player_ids[player_id])

                if len(current_lineup) == 5:
                    substitution_in_progress = False