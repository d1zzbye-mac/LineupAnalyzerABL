import csv
from prettytable import PrettyTable


def PrintLineups(
        lineups: dict[tuple[int, ...]: list[int]],
        players: dict[int: set[str, str]],
        sort_by):
    if sort_by is None:
        sort_by = 'eff'
    table = PrettyTable()
    table.field_names = ["1", "2", "3", "4", "5", "+/-", "minutes"]
    table.sortby = "+/-" if sort_by == 'eff' else "minutes"
    table.reversesort = True
    for lineup in lineups.keys():
        row = []
        for player_id in lineup:
            row.append(f'{players[player_id][0]} {players[player_id][1]}')
        row.append(lineups[lineup][0])
        row.append(round(lineups[lineup][1] / 60, 1))
        table.add_row(row)
    print(table)


def SortByMinutes(elem: list[str, int]):
    return elem[-1]


def SortByPlusMinus(elem: list[str, int]):
    return elem[-2]


def WriteToCSV(
        filename: str,
        lineups: dict[tuple[int, ...]: list[int]],
        players: dict[int: set[str, str]],
        sort_by):
    if sort_by is None:
        sort_by = 'eff'
    with open(filename, 'w') as f:
        writer = csv.writer(f)
        header = [1, 2, 3, 4, 5, 'plus_minus', 'minutes']
        writer.writerow(header)
        rows = []
        for lineup in lineups.keys():
            row = []
            for player_id in lineup:
                row.append(f'{players[player_id][0]} {players[player_id][1]}')
            row.append(lineups[lineup][0])
            row.append(round(lineups[lineup][1] / 60, 1))
            rows.append(row)
        if sort_by == 'eff':
            rows.sort(key=SortByPlusMinus, reverse=True)
        else:
            rows.sort(key=SortByMinutes, reverse=True)
        writer.writerows(rows)
    print(f"Информация записана в {filename}.")
