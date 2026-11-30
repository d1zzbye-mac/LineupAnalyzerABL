import os

from help.loader import load_env_values, init_stats_cli_parser
from api.calls import team_schedules_and_players
from calculations.team_report import team_player_stats
from output.stats import print_stats, write_player_csv

def main():
    args = init_stats_cli_parser()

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
        player_stats = team_player_stats(base_url, team_id, schedules[team_id], players)
        if args.csv:
            write_player_csv(args.csv[i], player_stats, players)
        else:
            print_stats(player_stats, players)


if __name__ == '__main__':
    main()
