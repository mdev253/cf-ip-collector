#!/usr/bin/env python3
"""Convert CloudflareSpeedTest CSV output into a detailed JSON document."""

from __future__ import annotations

import argparse
import csv
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

IP_COLUMN = "IP 地址"
REQUIRED_COLUMNS = {
    IP_COLUMN,
    "已发送",
    "已接收",
    "丢包率",
    "平均延迟",
    "下载速度(MB/s)",
    "地区码",
}


def number(value: str | None) -> float | None:
    if value is None or not value.strip():
        return None
    try:
        return float(value.strip())
    except ValueError:
        return None


def integer(value: str | None) -> int | None:
    parsed = number(value)
    return int(parsed) if parsed is not None else None


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            return []
        missing = REQUIRED_COLUMNS.difference(reader.fieldnames)
        if missing:
            raise ValueError(
                f"{path} is missing CSV column(s): {', '.join(sorted(missing))}"
            )
        return [row for row in reader if (row.get(IP_COLUMN) or "").strip()]


def atomic_json_write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary_name, path)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--family", required=True, choices=("ipv4", "ipv6"))
    parser.add_argument("--speed-input", type=Path)
    args = parser.parse_args()

    rows = read_rows(args.input)
    if not rows:
        print(f"WARNING: no result rows in {args.input}; existing JSON is untouched.")
        return 3

    speed_by_ip: dict[str, float] = {}
    if args.speed_input and args.speed_input.is_file():
        for row in read_rows(args.speed_input):
            ip = (row.get(IP_COLUMN) or "").strip()
            speed = number(row.get("下载速度(MB/s)"))
            if ip and speed is not None and speed > 0:
                speed_by_ip[ip] = speed

    results: list[dict[str, Any]] = []
    for row in rows:
        ip = (row.get(IP_COLUMN) or "").strip()
        loss_ratio = number(row.get("丢包率"))
        speed = speed_by_ip.get(ip)
        results.append(
            {
                "ip": ip,
                "sent": integer(row.get("已发送")),
                "received": integer(row.get("已接收")),
                "packet_loss_percent": (
                    round(loss_ratio * 100, 4) if loss_ratio is not None else None
                ),
                "latency_ms": number(row.get("平均延迟")),
                "download_speed_MBps": speed,
                "download_speed_tested": speed is not None,
                "colo": (row.get("地区码") or "").strip() or None,
            }
        )

    payload = {
        "schema_version": 1,
        "ip_version": args.family,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "XIU2/CloudflareSpeedTest",
        "source_repository": "https://github.com/XIU2/CloudflareSpeedTest",
        "total": len(results),
        "download_speed_note": (
            "Download speed is measured only for the 10 lowest-latency candidates; "
            "null means it was not measured or no valid speed result was returned."
        ),
        "results": results,
    }

    atomic_json_write(args.output, payload)
    print(f"Wrote {len(results)} {args.family} result(s) to {args.output}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
