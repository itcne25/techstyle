"""Calculate the five course metrics from a CSV deployment log."""

import argparse
import csv
from datetime import datetime
from statistics import median


def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def hours(start, end):
    return (timestamp(end) - timestamp(start)).total_seconds() / 3600


def level(value, thresholds, qualifies):
    if value is None:
        return "–"
    return next(
        (name for name, limit in zip(("Elite", "Hoch", "Mittel"), thresholds)
         if qualifies(value, limit)),
        "Niedrig",
    )


def report(rows, days):
    count = len(rows)
    failed = [row for row in rows if row["failed"] == "ja"]
    lead = [hours(row["committed_at"], row["deployed_at"]) for row in rows]
    recovery = [hours(row["deployed_at"], row["restored_at"])
                for row in failed if row["restored_at"]]
    if any(duration < 0 for duration in lead + recovery):
        raise ValueError("Commit oder Wiederherstellung liegt auf der falschen Seite des Deployments.")

    frequency = count / days
    lead_time = median(lead) if lead else None
    failure_rate = 100 * len(failed) / count if count else None
    recovery_time = median(recovery) if recovery else None
    rework_rate = 100 * sum(row["rework"] == "ja" for row in rows) / count if count else None
    metrics = [
        ("Deployment Frequency", frequency, "/ Tag", level(frequency, (1, 1 / 7, 1 / 30), float.__ge__)),
        ("Lead Time for Changes", lead_time, "h", level(lead_time, (24, 168, 720), float.__lt__)),
        ("Change Failure Rate", failure_rate, "%", level(failure_rate, (5, 10, 20), float.__le__)),
        ("Failed Deployment Recovery Time", recovery_time, "h", level(recovery_time, (1, 24, 168), float.__lt__)),
        ("Rework Rate", rework_rate, "%", "–"),
    ]
    lines = [f"{count} Deployments in {days} Tagen, {len(failed)} zugeordnete Fehler, "
             f"{len(recovery)} mit dokumentierter Wiederherstellung.", "",
             "| Metrik | Wert | Kursskala |", "| --- | ---: | --- |"]
    for name, value, unit, rating in metrics:
        formatted = "–" if value is None else f"{value:.2f} {unit}"
        lines.append(f"| {name} | {formatted} | {rating} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file")
    parser.add_argument("--tage", type=int, default=28)
    args = parser.parse_args()
    if args.tage < 1:
        parser.error("--tage muss positiv sein")
    with open(args.csv_file, encoding="utf-8-sig", newline="") as source:
        print(report(list(csv.DictReader(source)), args.tage))


if __name__ == "__main__":
    main()
