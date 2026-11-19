import argparse

import os
from dotenv import load_dotenv

from process import *
from print_tables import *

def InitParser():
    parser = argparse.ArgumentParser(description='')

    parser.add_argument('-s', '--seasons', type=int, help='Количество сезонов, используемое в подсчётах.')
    parser.add_argument('-p', '--player', type=int, help='Рассматривать только составы с участием игрока.', action='append')
    parser.add_argument('--sort', type=str, help='Сортировка результатов, может принимать значения eff (по умолчанию) и min')
    parser.add_argument('--csv', type=str, help='Вывод результатов в формате csv', action='append')

    args = parser.parse_args()
    return args


def LoadEnvValues(path: str):
    if os.path.exists(path):
        load_dotenv(path)
    else:
        print("Ошибка: не настроен файл окружения .env. Проверьте .env.example")
        exit(1)


def main():
    args = InitParser()
    if args.sort and args.sort not in ('min', 'eff'):
        print("Ошибка: неизвестный ключ сортировки. Воспользуйтесь `python main.py -h` для помощи.")
        exit(2)

    dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
    LoadEnvValues(dotenv_path)

    base_url = "https://mtgame.ru/api/v1"
    abl_teams = [int(x) for x in os.environ.get("ABL_TEAMS_ID").split(',')]
    if args.csv and len(args.csv) != len(abl_teams):
        print("Ошибка: количество выходных файлов должно совпадать с количеством рассматриваемых комманд.")
        exit(3)

    season_count = int(os.environ.get("SEASON_COUNT"))

    players = {}
    for i, team_id in enumerate(abl_teams):
        lineups = {}
        tournament_ids, tournament_team_ids = GetTournamentAndTeamIds(base_url, team_id, season_count)
        for season_id in tournament_team_ids.keys():
            for tournament_team_id in tournament_team_ids.get(season_id):
                game_ids = GetGameIds(base_url, season_id, tournament_team_id, team_id)
                CreateLineupChart(base_url, game_ids, team_id, lineups)
                print(game_ids)
            for tournament_id in tournament_ids.get(season_id):
                GetTournamentPlayers(base_url, tournament_id, players)
        if args.csv:
            WriteToCSV(args.csv[i], lineups, players, args.sort)
        else:
            PrintLineups(lineups, players, args.sort)
        print()


if __name__ == '__main__':
    main()