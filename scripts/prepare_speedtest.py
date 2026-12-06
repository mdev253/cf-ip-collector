#!/usr/bin/env python3
"""Select the lowest-latency addresses for the optional download test."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

IP_COLUMN = "IP 地址"
LATENCY_COLUMN = "平均延迟"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be at least 1")

    with args.input.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or IP_COLUMN not in reader.fieldnames:
            raise SystemExit(f"CSV is missing required column: {IP_COLUMN}")

        rows = []
        for row in reader:
            ip = (row.get(IP_COLUMN) or "").strip()
            if not ip:
                continue
            try:
                latency = float((row.get(LATENCY_COLUMN) or "").strip())
            except ValueError:
                latency = float("inf")
            rows.append((latency, ip))

    rows.sort(key=lambda item: item[0])
    selected = [ip for _, ip in rows[: args.limit]]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(f"{ip}\n" for ip in selected), encoding="utf-8")
    print(f"Prepared {len(selected)} IP(s) for download-speed measurement.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
