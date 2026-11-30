import csv

from prettytable import PrettyTable

from calculations.advanced_stats import ratio, RATES

BASE = ["Player", "G", "GS", "MP"]
REGULAR = BASE + ["PTS", "TRB", "DRB", "ORB", "AST", "AST/TOV", "STL", "BLK", "TOV"]
SHOOTING = BASE + ["FGM/FGA", "FG%", "2PM/2PA", "2P%", "3PM/3PA", "3P%", "FTM/FTA", "FT%",
                   "EFG%", "TS%", "FTr", "3PAr"]
ADVANCED = BASE + ["EFG%", "TS%", "FTr", "3PAr", "TRB%", "DRB%", "ORB%", "AST%", "STL%", "BLK%",
                   "TOV%", "USG%", "ORtg", "DRtg", "NetRtg", "Pos"]


def percent(num, den):
    return ratio(100 * num, den)


def player_rows(stats, players):
    rows = []
    for player, s in stats.items():
        g = s["games"]
        if not g:
            continue
        row = {"Player": " ".join(players[player]) if player in players else str(player),
               "G": g, "GS": s["games_started"], "MP": s["minutes_played"] / g, "Pos": s.get("pos")}
        for key in ("pts", "trb", "drb", "orb", "ast", "stl", "blk", "tov"):
            row[key.upper()] = s[key] / g
        row["AST/TOV"] = ratio(s["ast"], s["tov"])
        fga = s["field_goals_attempts"]
        for label, made, attempts in [("FG", s["field_goals_made"], fga), ("2P", s["2pt_made"], s["2pt_attempts"]),
                                      ("3P", s["3pt_made"], s["3pt_attempts"]), ("FT", s["ft_made"], s["ft_attempts"])]:
            row[f"{label}M/{label}A"] = f"{made/g:.2f}/{attempts/g:.2f}"
            row[label + "%"] = percent(made, attempts)
        row["EFG%"] = percent(s["field_goals_made"] + 0.5 * s["3pt_made"], fga)
        row["TS%"] = percent(s["pts"], 2 * (fga + 0.44 * s["ft_attempts"]))
        row["FTr"] = ratio(s["ft_attempts"], fga)
        row["3PAr"] = ratio(s["3pt_attempts"], fga)
        labels = ("AST%", "BLK%", "STL%", "USG%", "TRB%", "DRB%", "ORB%", "TOV%", "ORtg", "DRtg")
        for key, label in zip(RATES, labels):
            row[label] = percent(s.get(key + "_num", 0), s.get(key + "_den", 0))
        row["NetRtg"] = row["ORtg"] - row["DRtg"] if None not in (row["ORtg"], row["DRtg"]) else None
        rows.append({k: round(v, 2) if isinstance(v, float) else v for k, v in row.items()})
    return sorted(rows, key=lambda row: row["MP"], reverse=True)


def print_stats(stats, players):
    rows = player_rows(stats, players)
    for columns in (REGULAR, SHOOTING, ADVANCED):
        table = PrettyTable(columns)
        for row in rows:
            table.add_row([row[c] if row[c] is not None else "—" for c in columns])
        print(table)


def write_player_csv(filename, stats, players):
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(dict.fromkeys(REGULAR + SHOOTING + ADVANCED)))
        writer.writeheader()
        writer.writerows(player_rows(stats, players))
