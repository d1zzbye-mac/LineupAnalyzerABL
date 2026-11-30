import os

from help.loader import init_lineup_cli_parser, load_env_values
from api.calls import team_schedules_and_players, complete_player_names
from calculations.lineup import create_lineup_chart
from output.lineups import print_lineups, write_to_csv


def main():
    args = init_lineup_cli_parser()
    dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
    load_env_values(dotenv_path)

    base_url = "https://mtgame.ru/api/v1"
    abl_teams = [int(x) for x in os.environ.get("ABL_TEAMS_ID").split(',')]
    if args.csv and len(args.csv) != len(abl_teams):
        print("Ошибка: количество выходных файлов должно совпадать с количеством рассматриваемых комманд.")
        exit(3)

    season_count = args.seasons if args.seasons is not None else int(os.environ.get("SEASON_COUNT", 2))

    schedules, players = team_schedules_and_players(base_url, abl_teams, season_count)
    for i, team_id in enumerate(abl_teams):
        lineups = {}
        games = {g for season in schedules[team_id].values() for g in season}
        create_lineup_chart(base_url, sorted(games), team_id, lineups)
        if args.player:
            lineups = {key: value for key, value in lineups.items() if set(args.player) <= set(key)}
        complete_player_names(base_url, games, {p for lineup in lineups for p in lineup}, players)
        if args.csv:
            write_to_csv(args.csv[i], lineups, players, args.sort)
        else:
            print_lineups(lineups, players, args.sort)
        print()


if __name__ == '__main__':
    main()
