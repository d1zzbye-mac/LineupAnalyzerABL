from collections import Counter
from dataclasses import dataclass
import warnings

from api.cache import FORMULA_VERSION, cached
from api.calls import game_data, get_player_in_game_ids, read_game_logs
from calculations.lineup import chronological, game_lineups, LineupDataError, starting_players


def count_team_possessions(
        base_url: str,
        game_id: int,
        team_id: int,
) -> int:
    """Подсчитывает количество владений команды с идентификатором `team_id` в заданной игре"""
    logs_json = read_game_logs(base_url, game_id)

    player_ids = get_player_in_game_ids(
        base_url, game_id, team_id
    )
    game_player_ids = set(map(int, player_ids.keys()))

    made_shots = {
        "two_point_made",
        "three_point_made",
    }

    missed_shots = {
        "two_point_attempt",
        "three_point_attempt",
    }

    free_throws = {
        "free_throw_made",
        "free_throw_attempt",
    }

    fouls = {
        "personal_foul",
        "disruptive_foul",
        "technical_foul_1",
    }

    relevant_events = (
            made_shots
            | missed_shots
            | free_throws
            | fouls
            | {
                "offensive_rebound",
                "defensive_rebound",
                "turnover",
                "steal",
            }
    )

    timetable = [
        (
            int(x["game_user_id"])
            if x.get("game_user_id") else None,

            x["log_type"],
            int(x["time"]),
            int(x["period"]),

            int(x["foul_on_game_user_id"])
            if x.get("foul_on_game_user_id") else None,
        )
        for x in chronological(logs_json)
        if x["log_type"] in relevant_events
    ]

    possessions = 0

    # True  — наша команда
    # False — команда соперника
    # None  — владение неизвестно
    current_team = None
    current_period = None
    possession_active = False

    # Тип фола, предшествующего штрафным
    pending_foul = None

    def change_possession(
            new_team,
            active: bool = True,
    ) -> None:
        nonlocal possessions
        nonlocal current_team
        nonlocal possession_active

        if current_team != new_team:
            if current_team is True and possession_active:
                possessions += 1

            current_team = new_team
            possession_active = active

        else:
            possession_active |= active

    for i, event in enumerate(timetable):
        player_id, log_type, time, period, foul_on = event

        # Смена периода
        if period != current_period:
            change_possession(None, False)
            current_period = period
            pending_foul = None

        next_event = (
            timetable[i + 1]
            if i + 1 < len(timetable)
               and timetable[i + 1][3] == period
            else None
        )

        prev_event = (
            timetable[i - 1]
            if i > 0
               and timetable[i - 1][3] == period
            else None
        )

        # Фолы обрабатываются отдельно
        if log_type in fouls:
            pending_foul = log_type
            continue

        if player_id is None:
            continue

        event_team = player_id in game_player_ids

        # Фол не должен влиять на будущие штрафные,
        # если между ними уже возобновилась игра
        if log_type not in free_throws:
            pending_foul = None

        # Успешный бросок с игры
        if log_type in made_shots:
            change_possession(event_team)

            and_one = False

            # Проверка последовательности:
            # успешный бросок -> фол -> штрафной
            if (
                    next_event is not None
                    and next_event[1] == "personal_foul"
                    and next_event[4] == player_id
                    and i + 2 < len(timetable)
            ):
                ft_event = timetable[i + 2]

                and_one = (
                        ft_event[1] in free_throws
                        and ft_event[0] == player_id
                        and ft_event[3] == period
                )

            # В протоколе фол может предшествовать попаданию
            if (prev_event and prev_event[1] == "personal_foul" and prev_event[4] == player_id
                    and next_event and next_event[1] in free_throws and next_event[0] == player_id):
                and_one = True
            if not and_one:
                change_possession(not event_team, False)

        # Неуспешный бросок
        elif log_type in missed_shots:
            change_possession(event_team)

        # Подбор
        elif log_type in {
            "offensive_rebound",
            "defensive_rebound",
        }:
            change_possession(event_team)

        # Потеря
        elif log_type == "turnover":
            change_possession(event_team)
            change_possession(not event_team, False)

        # Перехват
        elif log_type == "steal":

            def is_paired_turnover(other):
                return (
                        other is not None
                        and other[0] is not None
                        and other[1] == "turnover"
                        and other[2] == time
                        and (
                                other[0] in game_player_ids
                        ) != event_team
                )

            if is_paired_turnover(next_event):
                # Смена владения будет обработана
                # следующим событием turnover
                continue

            if not is_paired_turnover(prev_event):
                # Перехват без зарегистрированной потери
                change_possession(not event_team)

            change_possession(event_team)

        # Штрафные броски
        elif log_type in free_throws:

            # Технический штрафной не влияет
            # на текущее владение
            if pending_foul == "technical_foul_1":
                pending_foul = None
                continue

            change_possession(event_team)

            # Проверка продолжения серии штрафных.
            # Совпадение time не требуется.
            next_is_free_throw = (
                    next_event is not None
                    and next_event[1] in free_throws
                    and next_event[0] == player_id
            )

            if next_is_free_throw:
                continue

            # После неспортивного фола команда
            # сохраняет владение
            if pending_foul == "disruptive_foul":
                pending_foul = None
                continue

            # Последний успешный штрафной
            if log_type == "free_throw_made":
                change_possession(not event_team, False)

            # После промаха владение будет определено
            # последующим подбором или другим событием

            pending_foul = None

    # Завершение последнего владения
    change_possession(None, False)

    return possessions


@dataclass
class Box:
    two_pa: int
    two_pm: int
    three_pa: int
    three_pm: int
    fta: int
    ftm: int
    pts: int
    orb: int
    drb: int
    trb: int
    ast: int
    stl: int
    blk: int
    tov: int
    pf: int
    mp: float

    @classmethod
    def from_row(cls, row):
        keys = ("two_point_attempts", "two_points_made", "three_point_attempts", "three_points_made",
                "free_throw_attempts", "free_throws_made", "points", "offensive_rebounds",
                "defensive_rebounds", "rebounds", "assists", "steals", "blocks", "turnovers",
                "personal_fouls")
        return cls(*(int(row[k]) for k in keys), mp=int(row["game_time"]) / 60)

    @property
    def fga(self):
        return self.two_pa + self.three_pa

    @property
    def fgm(self):
        return self.two_pm + self.three_pm

    @property
    def used(self):
        return self.fga + 0.44 * self.fta + self.tov

    @property
    def missed_ft_pos(self):
        return 0.4 * self.fta * (1 - self.ftm / self.fta) ** 2 if self.fta else 0

    @property
    def scoring_pos(self):
        return self.fgm + 0.4 * self.fta - self.missed_ft_pos


def ratio(num, den):
    return num / den if den > 0 else None


def offense(p, t, o, fraction):
    """Оценивает созданные игроком очки и использованные владения по методу Оливера"""
    # При отсутствии попаданий поправка на результативные передачи не требуется
    shot_factor = 1.0
    if p.fgm:
        qast = fraction * 1.14 * (t.ast - p.ast) / t.fgm
        if abs(1 - fraction) > 1e-9:
            partner_makes = fraction * t.fgm - p.fgm
            if partner_makes <= 0:
                return None
            qast += (1 - fraction) * (fraction * t.ast - p.ast) / partner_makes
        shot_factor -= 0.5 * (p.pts - p.ftm) / (2 * p.fga) * qast

    ast_part = ast_points = 0
    if p.ast:
        if t.fga <= p.fga or t.fgm <= p.fgm:
            return None
        ast_part = 0.5 * ((t.pts - t.ftm) - (p.pts - p.ftm)) / (2 * (t.fga - p.fga)) * p.ast
        ast_points = 2 * (1 + 0.5 * (t.three_pm - p.three_pm) / (t.fgm - p.fgm)) * ast_part

    rebound_rate = ratio(t.orb, t.orb + o.drb) or 0
    play = ratio(t.scoring_pos, t.fga + 0.4 * t.fta + t.tov) or 0
    weight_num = (1 - rebound_rate) * play
    weight = ratio(weight_num, weight_num + rebound_rate * (1 - play)) or 0
    credit = weight * play
    correction = 1 - (ratio(t.orb * credit, t.scoring_pos) or 0)
    scoring = (p.fgm * shot_factor + ast_part + 0.4 * p.fta - p.missed_ft_pos) * correction + p.orb * credit
    used = scoring + (p.fga - p.fgm) * (1 - 1.07 * rebound_rate) + p.missed_ft_pos + p.tov
    produced = ((2 * p.fgm + p.three_pm) * shot_factor + ast_points + p.ftm) * correction
    produced += p.orb * credit * (ratio(t.pts, t.scoring_pos) or 0)
    return (produced, used) if used > 0 else None


def defense(p, t, o, possessions):
    """Оценивает пропущенные очки и владения в защите за время игрока на площадке"""
    if not possessions or not o.mp or not t.mp or not p.mp:
        return None
    dfg = ratio(o.fgm, o.fga) or 0
    orb = ratio(o.orb, o.orb + t.drb) or 0
    numerator = dfg * (1 - orb)
    weight = ratio(numerator, numerator + (1 - dfg) * orb) or 0
    miss = weight * (1 - 1.07 * orb)
    stops = p.stl + p.blk * miss + p.drb * (1 - weight)
    stops += ((o.fga - o.fgm - t.blk) * miss + o.tov - t.stl) * p.mp / t.mp
    stops += (ratio(p.pf, t.pf) or 0) * o.missed_ft_pos
    faced = possessions * p.mp / o.mp
    team_ppp = o.pts / possessions
    allowed = 0.8 * team_ppp + 0.2 * (ratio(o.pts, o.scoring_pos) or 0) * (1 - stops / faced)
    return allowed * faced, faced


POSITION = {"trb": 8.668, "stl": -2.486, "pf": 0.992, "ast": -3.536, "blk": 1.667}
RATES = ("ast_rate", "blk_rate", "stl_rate", "usage", "trb_rate", "drb_rate",
         "orb_rate", "tov_rate", "offensive_rtg", "defensive_rtg")


def match_stats(base_url, game_id, team_id):
    data = game_data(base_url, game_id)
    teams = {int(r["team_id"]): r for r in data["teams"].values() if isinstance(r, dict) and "team_id" in r}
    opponent_id, = teams.keys() - {team_id}
    t, o = Box.from_row(teams[team_id]), Box.from_row(teams[opponent_id])
    ids = get_player_in_game_ids(base_url, game_id, team_id)
    try:
        chart = game_lineups(base_url, game_id, team_id)
    except LineupDataError as error:
        # При ошибке в журнале замен используем статистику из протокола матча
        warnings.warn(f"{error}. События этого матча исключены из расчёта позиции.")
        starters = starting_players(chronological(data["logs"]), ids)
        chart = {"starters": [ids[k] for k in starters], "on_court": {}, "individual": {}}
    on_court = {int(k): v for k, v in chart["on_court"].items()}
    individual = {int(k): v for k, v in chart["individual"].items()}
    opp_pos = count_team_possessions(base_url, game_id, opponent_id)
    appeared = {int(e["game_user_id"]) for e in data["logs"]
                if e["log_type"] == "enter_game" and e.get("game_user_id")}
    result = {}
    for row in data["players"]:
        actor = int(row["game_user_id"])
        if actor not in ids or (not int(row["game_time"]) and actor not in appeared):
            continue
        p = Box.from_row(row)
        player = ids[actor]
        values = {k: getattr(p, k) for k in ("pts", "orb", "drb", "trb", "ast", "stl", "blk", "tov", "pf")}
        values.update(games=1, games_started=int(player in chart["starters"]), minutes_played=p.mp,
                      field_goals_made=p.fgm, field_goals_attempts=p.fga, ft_made=p.ftm, ft_attempts=p.fta)
        for prefix, made, attempts in [("2pt", p.two_pm, p.two_pa), ("3pt", p.three_pm, p.three_pa)]:
            values[prefix + "_made"] = made
            values[prefix + "_attempts"] = attempts
        share = 5 * p.mp / t.mp if t.mp > 0 else 0
        for key in POSITION:
            count = individual.get(player, {}).get(key, 0)
            available = on_court.get(player, {}).get(key, 0)
            values["player_" + key] = count
            values["court_" + key] = available
        if t.mp > 0:
            pairs = {
                "ast_rate": (p.ast, share * t.fgm - p.fgm),
                "blk_rate": (p.blk, share * o.two_pa),
                "stl_rate": (p.stl, share * opp_pos),
                "usage": (p.used, share * t.used),
                "trb_rate": (p.trb, share * (t.trb + o.trb)),
                "drb_rate": (p.drb, share * (t.drb + o.orb)),
                "orb_rate": (p.orb, share * (t.orb + o.drb)),
                "tov_rate": (p.tov, p.used),
                "offensive_rtg": offense(p, t, o, share),
                "defensive_rtg": defense(p, t, o, opp_pos),
            }
            for key, pair in pairs.items():
                if pair is not None and pair[1] > 0:
                    values[key + "_num"], values[key + "_den"] = pair
        result[player] = values
    return result


def calculate_advanced_stats(base_url, game_ids, team_id, player_stats):
    for game_id in dict.fromkeys(game_ids):
        rows = cached((base_url, "stats", FORMULA_VERSION, game_id, team_id),
                      lambda: match_stats(base_url, game_id, team_id))
        for player, values in rows.items():
            total = player_stats.setdefault(int(player), Counter())
            for key, value in values.items():
                total[key] = total.get(key, 0) + value


def calculate_smooth_position_estimate(stats, listed_position):
    raw = 2.130
    for key, coefficient in POSITION.items():
        share = ratio(stats["player_" + key], stats["court_" + key])
        if share is None:
            return listed_position
        raw += coefficient * share
    if listed_position is None:
        return raw
    minutes = stats["minutes_played"]
    return (raw * minutes + listed_position * 50) / (minutes + 50)


def season_positions(rows, listed):
    raw = {p: calculate_smooth_position_estimate(s, listed.get(p)) for p, s in rows.items()}
    known = {p: value for p, value in raw.items() if value is not None}
    if not known:
        return raw
    minutes = sum(rows[p]["minutes_played"] for p in known)
    if not minutes:
        return raw
    low, high = 1 - max(known.values()), 5 - min(known.values())
    for _ in range(50):
        shift = (low + high) / 2
        total = sum(rows[p]["minutes_played"] * min(5, max(1, v + shift)) for p, v in known.items())
        if total < 3 * minutes:
            low = shift
        else:
            high = shift
    return {p: min(5, max(1, v + shift)) if v is not None else None for p, v in raw.items()}
