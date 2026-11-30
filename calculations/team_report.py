from collections import Counter
from api.calls import complete_player_names
from calculations.advanced_stats import calculate_advanced_stats, season_positions

players_positions = {146563: 3, 20413: 4, 102684: 5, 113840: 5, 123878: 1, 198058: 2, 53884: 5, 100282: 2, 84379: 3,
                     66172: 2, 100279: 1, 198168: 3, 22833: 3, 213132: 2, 120974: 3, 146547: 4, 100281: 3, 125822: 1,
                     124826: 1, 106212: 1, 176055: 2, 70298: 1, 177897: 4, 74522: 2, 198051: 5, 198215: 4, 198448: 5,
                     198150: 2, 20779: 1, 198049: 2, 213738: 1, 198117: 5}


def team_player_stats(base_url, team_id, schedule, players):
    player_stats = {}
    position_sum, position_minutes = Counter(), Counter()
    for games in schedule.values():
        season_stats = {}
        calculate_advanced_stats(base_url, sorted(games), team_id, season_stats)
        positions = season_positions(season_stats, players_positions)
        for player, values in season_stats.items():
            player_stats.setdefault(player, Counter()).update(values)
            if positions[player] is not None:
                minutes = values["minutes_played"]
                position_sum[player] += positions[player] * minutes
                position_minutes[player] += minutes
    games = (g for season in schedule.values() for g in season)
    complete_player_names(base_url, games, player_stats, players)
    for player, values in player_stats.items():
        values["pos"] = position_sum[player] / position_minutes[player] if position_minutes[player] else None
    return player_stats
