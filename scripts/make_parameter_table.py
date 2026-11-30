"""Write docs/parameters.md from data/parameters.csv so the two never drift apart.

    python scripts/make_parameter_table.py
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fmt(row):
    a, b, c = row["a"], row["b"], row["c"]
    if row["dist"] == "const":
        return a
    if row["dist"] == "uniform":
        return f"{a} to {b} (uniform)"
    if row["dist"] == "triangular":
        return f"{a} to {c}, mode {b} (triangular)"
    if row["dist"] == "normal":
        return f"{a} +/- {b} (normal, SD)"
    return "?"


def main():
    with open(ROOT / "data" / "parameters.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    lines = [
        "# Parameters",
        "",
        "Generated from `data/parameters.csv` by `scripts/make_parameter_table.py`. Edit the CSV, not this file.",
        "",
    ]
    for group in dict.fromkeys(r["group"] for r in rows):
        lines += [f"## {group.replace('_', ' ').capitalize()}", "",
                  "| Name | Value | Unit | Source | Note |", "|---|---|---|---|---|"]
        for r in rows:
            if r["group"] == group:
                note = r["note"].replace("|", "/")
                lines.append(f"| `{r['name']}` | {fmt(r)} | {r['unit']} | {r['source']} | {note} |")
        lines.append("")
    (ROOT / "docs" / "parameters.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
