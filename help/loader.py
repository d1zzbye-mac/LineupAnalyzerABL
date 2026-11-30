import os
import argparse
from dotenv import load_dotenv


def load_env_values(path: str):
    """Загружает значения из `.env` в окружение"""
    if os.path.exists(path):
        load_dotenv(path)
    else:
        print("Ошибка: не настроен файл окружения .env. Проверьте .env.example")
        exit(1)


def init_lineup_cli_parser():
    """Инициализирует команды для взаимодействия с cli программы анализа составов"""
    parser = argparse.ArgumentParser()

    parser.add_argument('-s', '--seasons', type=int, help='Количество сезонов, используемое в подсчётах.')
    parser.add_argument('-p', '--player', type=int, help='Рассматривать только составы с участием игрока.',
                        action='append')
    parser.add_argument('--sort', choices=('eff', 'min'),
                        help='Сортировка результатов, может принимать значения eff (по умолчанию) и min')
    parser.add_argument('--csv', type=str, help='Вывод результатов в формате csv', action='append')

    args = parser.parse_args()
    return args


def init_stats_cli_parser():
    """Инициализирует команды для взаимодействия с cli программы подсчёта продвинутой статистики"""
    parser = argparse.ArgumentParser()

    parser.add_argument('-s', '--seasons', type=int, help='Количество сезонов, используемое в подсчётах.')
    parser.add_argument('--csv', type=str, help='Вывод результатов в формате csv', action='append')

    args = parser.parse_args()
    return args
