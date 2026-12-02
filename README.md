# SIS 4 - Simple Performance Test - Software Testing

This repository contains local target server, Locust load test script, and raw CSV benchmark results for **SIS 4: Simple Performance Test** (Software Testing and Debugging, KBTU 2026). Full written report is submitted seperately as a Word document.

All tests run strictly against `http://127.0.0.1:8000` on localhost. No external websites or public APIs are used.

## What I changed in `target.py`

Starting from `target.py` in Week 12 handout, I made four changes:

- Increased worker limit from `WORKERS = 5` to `WORKERS = 8` via `threading.Semaphore(8)`.
- Added pre-generated in-memory catalog of **500 items** so data volume stays fixed across runs.
- Added four endpoints with different response delays:
  - `GET /health` - quick startup check without semaphore.
  - `GET /items` - returns paginated JSON slice (`?page=&limit=`) with `0.04s` delay.
  - `GET /items/<id>` - returns one item (200 or 404) with `0.05s` delay.
  - `GET /reports/summary` - slower aggregation endpoint over all 500 items with `0.15s` delay.
- Kept `log_message` silent so terminal output does not throttle throughput.

## Recorded Test Conditions

Every CSV file in `results/` was collected under exact enviroment below:

- **CPU:** 13th Gen Intel(R) Core(TM) i5-1335U (10 physical cores, 12 logical processors)
- **RAM:** 16 GB (15.63 GiB usable)
- **OS:** Windows 11 64-bit (`Windows-11-10.0.26300-SP0`, AMD64)
- **Python / Tool:** Python 3.13.7, Locust 2.47.0
- **Topology:** Localhost loopback (`http://127.0.0.1:8000`), server and Locust on same laptop
- **Data Volume:** 500 items in memory
- **Workload Mix:** 60% `GET /items`, 30% `GET /items/[id]`, 10% `GET /reports/summary`, think time `between(0.5, 1.5)` (mean `1.0s`)
- **Warm-up:** 15 seconds at 20 users (spawn rate 10/s), discarded from results
- **Measured Runs:** 5 load levels (`40, 100, 150, 200, 260` users), `60s` each, with `6s` cooldown between runs

## Repository Files

- `target.py` - local HTTP target server (`127.0.0.1:8000`)
- `locustfile.py` - Locust workload with weighted tasks and response checks
- `run_benchmarks.py` - runs warm-up and all 5 headless load levels, saving CSVs into `results/`
- `results/` - raw Locust CSV files (`run_stats.csv`, `run_stats_history.csv`, `run_failures.csv`) and `knee_curve.png`
- `requirements.txt` - Python dependency (`locust==2.47.0`)
- `AI_USAGE.md` - Level 1 AI usage disclosure

## How to Run

### 1. Install dependencies

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run manually with Locust Web UI

Open two seperate terminals with `.venv` active.

Terminal 1:

```powershell
python target.py
```

Terminal 2:

```powershell
locust -f locustfile.py --host http://127.0.0.1:8000
```

Open `http://localhost:8089` and test load steps (`40`, `100`, `150`, `200`, `260`). Stop test when done.

### 3. Reproduce all 5 headless CSV runs automatically

```powershell
python run_benchmarks.py
```

This starts `target.py`, runs 15s warm-up + 5 levels (60s each, aproximately 5.5 minutes total), writes CSVs to `results/users_<N>/`, and stops server.

## Summary of Measured Results

Values below come directly from `Aggregated` row of `results/users_<N>/run_stats.csv` (60s per level). Offered load is virtual users; throughput is completed requests per second.

| Offered Load (Users) | Total Requests (n) | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Error Rate (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 40 | 2202 | 37.06 | 42 | 150 | 150 | 56.4 | 0.00% |
| 100 | 5459 | 92.09 | 46 | 150 | 170 | 60.2 | 0.00% |
| 150 | 7902 | 133.31 | 75 | 200 | 240 | 91.4 | 0.00% |
| 200 | 8451 | 142.63 | 360 | 490 | 570 | 356.2 | 0.00% |
| 260 | 8594 | 144.89 | 750 | 890 | 970 | 729.6 | 0.00% |

Predicted knee from Little's Law was ~156 users (theoretical max 148.1 req/s). In measured performace tests, knee appeared near 150 users and throughput peaked at 144.89 req/s while latency grew sharply at 200 and 260 users.
