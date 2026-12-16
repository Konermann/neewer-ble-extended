"""Recompute CB100C timing values from the accompanying JSON Lines files."""

import json
import statistics
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path


def summarize(rows, fields):
    for field in fields:
        values = [r[field] for r in rows if field in r]
        if values:
            if len(values) != len(rows):
                raise ValueError(f"{field} missing for some trials")
            places = 0 if field in ("connect_ms", "query_ms") else 2
            yield f"{statistics.mean(values):.{places}f} ± {statistics.stdev(values):.{places}f}"
        else:
            yield "—"


def matched(rows):
    """Check all five cases, retaining every power-state mismatch."""
    cases = (
        ("Konermann", "standby"),
        ("yurijmikhalevich", "standby"),
        ("Konermann", "zero"),
        ("darinlarimore", "zero"),
        ("phtg", "zero"),
    )
    if len(rows) != 100:
        raise ValueError("Expected 20 complete rounds of five cases")
    order = [(r["driver"], r["mode"]) for r in rows]
    pairs = Counter()
    for start in range(0, 100, 5):
        group = order[start : start + 5]
        if set(group) != set(cases) or any(
            r["round"] != start // 5 + 1 for r in rows[start : start + 5]
        ):
            raise ValueError("Incomplete round")
        pairs.update(pairwise(group))
    if len(pairs) != 20 or set(pairs.values()) != {4}:
        raise ValueError("Unbalanced adjacent pairs")

    print("| Driver | Mode | First write | Gap | On | Off | On matches | Off matches |")
    print("| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, mode in cases:
        indices = [i for i, case in enumerate(order) if case == (name, mode)]
        if Counter(i % 5 for i in indices) != {i: 4 for i in range(5)}:
            raise ValueError(f"Unbalanced order for {name} {mode}")
        trials = [rows[i] for i in indices]
        standby = mode == "standby"
        for t in trials:
            if (
                t["baseline"] != "match"
                or t["on_opcodes"] != ([0x8D, 0x90] if standby else [0x90])
                or t["off_opcodes"] != ([0x8D] if standby else [0x90])
                or ("gap_ms" in t) != standby
            ):
                raise ValueError(f"Review baseline or write sequence for {name} {mode}")
        values = summarize(trials, ("first_ms", "gap_ms", "on_ms", "off_ms"))
        matches = [
            f"{sum(t[key] == 'match' for t in trials)}/{len(trials)}"
            for key in ("on_power", "off_power")
        ]
        print("| " + " | ".join([name, mode, *values, *matches]) + " |")


def main(path):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if any("error" in row for row in rows):
        raise ValueError("Check failed trials before summarizing")
    if rows and "mode" in rows[0]:
        return matched(rows)
    fields = ("connect_ms", "on_ms", "repeat_ms", "off_ms", "query_ms")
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
        print("| " + " | ".join([name, *summarize(trials, fields), success]) + " |")


if __name__ == "__main__":
    main(
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("cb100c.jsonl")
    )
