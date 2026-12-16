"""Recompute CB100C timing values from the accompanying JSON Lines file."""

import json
import statistics
import sys
from collections import Counter
from pathlib import Path


def summarize(rows):
    for field in ("connect_ms", "on_ms", "repeat_ms", "off_ms", "query_ms"):
        values = [r[field] for r in rows if field in r]
        if values:
            if len(values) != len(rows):
                raise ValueError(f"{field} missing for some trials")
            places = 0 if field in ("connect_ms", "query_ms") else 2
            yield f"{statistics.mean(values):.{places}f} ± {statistics.stdev(values):.{places}f}"
        else:
            yield "—"


def main(path):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if any("error" in row for row in rows):
        raise ValueError("Check failed trials before summarizing")
    names = ("Konermann", "darinlarimore", "phtg", "yurijmikhalevich")
    if len(rows) != 80 or {r["driver"] for r in rows} != set(names):
        raise ValueError("Expected 20 complete rounds of four drivers")
    print("| Driver | Connect | On | Repeat on | Off | Power check | Valid replies |")
    print("| :--- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in names:
        trials = [r for r in rows if r["driver"] == name]
        if [r["round"] for r in trials] != list(range(1, 21)):
            raise ValueError(f"Incomplete trials for {name}")
        positions = Counter(i % 4 for i, t in enumerate(rows) if t["driver"] == name)
        if positions != {0: 5, 1: 5, 2: 5, 3: 5}:
            raise ValueError(f"Unbalanced order for {name}")
        if not all(t["reused_link"] for t in trials):
            raise ValueError(f"Warm connection lost for {name}")
        counts = Counter(t["query"] for t in trials)
        success = (
            "—"
            if counts["unsupported"] == len(trials)
            else f"{counts['reply']}/{len(trials)}"
        )
        print("| " + " | ".join([name, *summarize(trials), success]) + " |")


if __name__ == "__main__":
    main(
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("cb100c.jsonl")
    )
