# cf-ip-collector

Daily Cloudflare IP performance collection using
[XIU2/CloudflareSpeedTest](https://github.com/XIU2/CloudflareSpeedTest) and GitHub Actions.

## What it does

- Runs daily at `00:17 UTC`.
- Can also be started manually from **Actions → Cloudflare IP Collector → Run workflow**.
- Uses the `ubuntu-26.04` GitHub-hosted runner.
- Downloads IPv4 and IPv6 candidate range lists from the upstream project.
- Tests latency and packet loss across the available candidates.
- Stores all qualifying latency-test results in `ips-v4.json` and `ips-v6.json`.
- Measures download speed for up to the 10 lowest-latency candidates per family.
- Commits JSON files only when their contents change.

## Output format

Each JSON file has metadata plus a `results` array. A result resembles:

```json
{
  "ip": "104.16.1.1",
  "sent": 3,
  "received": 3,
  "packet_loss_percent": 0.0,
  "latency_ms": 42.5,
  "download_speed_MBps": 12.4,
  "download_speed_tested": true,
  "colo": "FRA"
}
```

`download_speed_MBps` is `null` for results outside the download-speed sample.
`download_speed_tested` makes that distinction explicit.

## Important details

- **All results** means all IPs returned by the upstream tool after its
  latency/packet-loss checks. It does not mean every address in every Cloudflare
  CIDR block is exhaustively scanned. CloudflareSpeedTest samples addresses from
  IPv4 ranges by default; IPv6 candidates are limited to the upstream `ipv6.txt`.
- Download-speed testing is intentionally limited to 10 candidates per family.
  Change `--limit 10` and `-dn 10` in the workflow to increase the sample.
- IPv6 connectivity may not be available on every hosted runner. If the IPv6
  step fails or produces no usable rows, the workflow leaves the previous
  `ips-v6.json` unchanged instead of replacing it with an empty file.
- The scheduled workflow may start later than the exact cron time.
- The repository needs Actions write permission. The workflow declares
  `contents: write`; check **Settings → Actions → General → Workflow permissions**
  if commits are not permitted by repository policy.
- Results describe connectivity from the GitHub-hosted runner, not from every
  end-user network.

## Run locally

Requires Python 3 and a Linux build of CloudflareSpeedTest.

```bash
python scripts/prepare_speedtest.py --input result.csv --output candidates.txt --limit 10

python scripts/csv_to_json.py \
  --input result.csv \
  --output ips-v4.json \
  --family ipv4
```

## Responsible use

Use this project for performance measurement and diagnostics on services you
are authorized to test. Follow Cloudflare's terms and the upstream project's
usage guidance. Do not assume measured CDN addresses are suitable for uses
prohibited by the CDN provider.
