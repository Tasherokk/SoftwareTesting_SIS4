# AI Usage Disclosure (Level 1)

**Course:** Software Testing and Debugging (KBTU 2026)
**Assignment:** SIS 4 - Simple Performance Test
**Policy:** Level 1 (AI allowed with disclosure)

## 1. Tool Used

I used Gemini AI assistant as a helper during this assignment for checking formulas, fixing small Python/PowerShell issues, and reviewing report wording.

## 2. Summary of Prompts Used

1. Asked to verify my Little's Law calculation for weighted service time (`60% * 40ms + 30% * 50ms + 10% * 150ms = 54ms`), theoretical max throughput with 8 workers, and expected knee user count with 1.0s think time.
2. Asked how to use `catch_response=True` in Locust to check JSON fields on HTTP 200 responses, and how to run headless Locust cleanly from Python subprocess on Windows PowerShell without quoting bugs.
3. Asked for example `matplotlib` snippet to plot throughput and `p50`/`p95`/`p99` curves side by side from Locust `run_stats.csv`.
4. Asked for feedback on phrasing in report sections explaining gap between theoretical 148.15 req/s and measured 144.89 req/s.

## 3. Raw Output Excerpts

Short excerpts from raw assistant responses I used as reference:

```text
Weighted service time: 0.6*0.04 + 0.3*0.05 + 0.1*0.15 = 0.054 s
Max server capacity: 8 / 0.054 = 148.15 req/s
One user rate (1.0s think time): 1 / (1.0 + 0.054) = 0.9488 req/s
Users at knee: 148.15 / 0.9488 = 156.1 users
```

```python
with self.client.get("/items/1", name="GET /items/[id]", catch_response=True) as resp:
    if resp.status_code != 200:
        resp.failure(f"Status {resp.status_code}")
    elif "item" not in resp.json():
        resp.failure("Missing item key")
```

## 4. What I Verified and Changed Myself

- **Ran all tests locally:** Started `target.py` and executed all 5 headless Locust levels on my Windows 11 laptop (`127.0.0.1:8000`) to collect real CSV data.
- **Improved payload validation:** Expanded raw `catch_response` snippet with `try/except ValueError` around `response.json()` and exact checks on `total == 500`, `item["id"] == item_id`, and `by_category`.
- **Checked every percentile against raw CSV:** Opened `results/users_40/run_stats.csv` through `results/users_260/run_stats.csv` manually and checked `Request Count`, `Requests/s`, `50%`, `95%`, `99%`, `Average Response Time`, and `Failure Count` so no numbers were rounded wrong or averaged across runs.
- **Fixed knee marker on chart:** Initial chart marked observed knee at `200 users` using simple 95%-of-max-RPS threshold. After looking at curve and numbers (`150 users` is already bend point with `133.31 req/s` and `p50 = 75 ms`, while `200 users` is saturated at `360 ms`), I changed logic to mark `150 users` and fixed overlapping label positions.
- **Cleaned up code and repo structure:** Kept only files needed to reproduce test (`target.py`, `locustfile.py`, `run_benchmarks.py`, `results/`, `README.md`, `AI_USAGE.md`), verified zero errors on all runs, and recorded exact laptop hardware and software specs.
