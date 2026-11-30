"""Формирует и открывает интерактивную таблицу статистики игроков ABL"""
import argparse
import json
import os
from pathlib import Path
import webbrowser

from api.calls import get_team_entries, team_schedules_and_players
from calculations.team_report import team_player_stats
from help.loader import load_env_values
from output.stats import ADVANCED, REGULAR, SHOOTING, player_rows

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description="Интерактивная статистика игроков ABL")
    parser.add_argument("--output", type=Path, default=ROOT / "abl-stats.html")
    parser.add_argument("--no-open", action="store_true", help="Только сохранить HTML")
    args = parser.parse_args()
    load_env_values(str(ROOT / "cmd" / ".env"))
    teams = [int(value) for value in os.environ["ABL_TEAMS_ID"].split(",")]
    base_url = "https://mtgame.ru/api/v1"
    schedules, players = team_schedules_and_players(base_url, teams, int(os.getenv("SEASON_COUNT", 2)))
    reports = []
    for team in teams:
        schedule = schedules[team]
        stats = team_player_stats(base_url, team, schedule, players)
        entries = sorted(get_team_entries(base_url, team),
                         key=lambda r: int(r["tournament"]["season"]["id"]), reverse=True)
        name = next((r["name"] for r in entries if r.get("name")), f"Команда {team}")
        reports.append(dict(name=name, rows=player_rows(stats, players),
                            games=len({game for season in schedule.values() for game in season})))
    data = {"teams": reports, "columns": [REGULAR, SHOOTING, ADVANCED]}
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    html = (ROOT / "output" / "web.html").read_text(encoding="utf-8").replace("__REPORT_JSON__", payload)
    destination = args.output.resolve()
    destination.write_text(html, encoding="utf-8")
    print(destination)
    if not args.no_open:
        webbrowser.open(destination.as_uri())


if __name__ == "__main__":
    main()
