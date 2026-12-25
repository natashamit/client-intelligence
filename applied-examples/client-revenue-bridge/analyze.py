"""Reproducible client revenue bridge using synthetic CSV data."""

import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_clients(conn, data_path=ROOT / "synthetic_clients.csv"):
    conn.execute(
        "CREATE TABLE clients (client_id TEXT PRIMARY KEY NOT NULL, "
        "segment TEXT NOT NULL CHECK(length(trim(segment)) > 0 AND segment <> 'All clients'), "
        "prior_revenue_usd INTEGER NOT NULL CHECK(prior_revenue_usd >= 0), "
        "current_revenue_usd INTEGER NOT NULL CHECK(current_revenue_usd >= 0))"
    )
    with Path(data_path).open(newline="", encoding="utf-8") as source:
        rows = []
        for record in csv.DictReader(source):
            client_id = record["client_id"].strip()
            if not client_id:
                raise ValueError("Client IDs must be nonempty")
            rows.append((
                client_id,
                record["segment"].strip(),
                int(record["prior_revenue_usd"]),
                int(record["current_revenue_usd"]),
            ))
    if not rows:
        raise ValueError("At least one client record is required")
    conn.executemany("INSERT INTO clients VALUES (?, ?, ?, ?)", rows)


def analyze(data_path=ROOT / "synthetic_clients.csv"):
    with sqlite3.connect(":memory:") as conn:
        conn.row_factory = sqlite3.Row
        load_clients(conn, data_path)
        bridge = [
            dict(row)
            for row in conn.execute((ROOT / "revenue_bridge.sql").read_text())
        ]
        concentration = dict(
            conn.execute((ROOT / "concentration.sql").read_text()).fetchone()
        )
    for row in bridge:
        explained = sum(row[key] for key in (
            "new_revenue_usd", "expansion_usd",
            "contraction_usd", "no_current_revenue_usd",
        ))
        if explained != row["net_change_usd"]:
            raise ValueError(f"Bridge does not reconcile: {row['segment']}")
        if row["prior_revenue_usd"] + explained != row["current_revenue_usd"]:
            raise ValueError(f"Revenue does not reconcile: {row['segment']}")
    return bridge, concentration


def print_table(rows):
    columns = list(rows[0])
    print(" | ".join(columns))
    for row in rows:
        print(" | ".join("N/A" if row[key] is None else str(row[key]) for key in columns))


if __name__ == "__main__":
    bridge, concentration = analyze()
    print("REVENUE BRIDGE")
    print_table(bridge)
    print("\nCURRENT REVENUE CONCENTRATION")
    print_table([concentration])
