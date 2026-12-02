import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOST_URL = "http://127.0.0.1:8000"
HEALTH_URL = f"{HOST_URL}/health"
BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

WARMUP_USERS = 20
WARMUP_SPAWN_RATE = 10
WARMUP_DURATION = "15s"

RUN_DURATION = "60s"
COOLDOWN_SECONDS = 6

LOAD_LEVELS = [
    (40, 10),
    (100, 20),
    (150, 30),
    (200, 40),
    (260, 52),
]


def wait_for_health(timeout_seconds: float = 15.0) -> None:
    deadline = time.time() + timeout_seconds
    last_error = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=2.0) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
        time.sleep(0.3)
    raise RuntimeError(f"Server did not become ready at {HEALTH_URL}: {last_error}")


def run_locust_step(
    users: int,
    spawn_rate: int,
    duration: str,
    csv_prefix: Path | None = None,
) -> None:
    cmd = [
        sys.executable,
        "-m",
        "locust",
        "-f",
        str(BASE_DIR / "locustfile.py"),
        "--host",
        HOST_URL,
        "--headless",
        "--users",
        str(users),
        "--spawn-rate",
        str(spawn_rate),
        "--run-time",
        duration,
        "--only-summary",
    ]
    if csv_prefix is not None:
        csv_prefix.parent.mkdir(parents=True, exist_ok=True)
        cmd.extend(["--csv", str(csv_prefix)])

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    result = subprocess.run(cmd, cwd=str(BASE_DIR), env=env, check=False)
    if result.returncode not in (0, 1):
        raise RuntimeError(f"Locust exited unexpectedly with code {result.returncode}")


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Starting local target server at {HOST_URL}...")
    server_proc = subprocess.Popen(
        [sys.executable, str(BASE_DIR / "target.py")],
        cwd=str(BASE_DIR),
    )

    try:
        wait_for_health()
        print("Target server is ready (/health returned HTTP 200).\n")

        print(
            f"Running warm-up: {WARMUP_USERS} users, spawn rate {WARMUP_SPAWN_RATE}/s, "
            f"duration {WARMUP_DURATION}..."
        )
        run_locust_step(
            users=WARMUP_USERS,
            spawn_rate=WARMUP_SPAWN_RATE,
            duration=WARMUP_DURATION,
            csv_prefix=None,
        )
        print(f"Warm-up finished. Waiting {COOLDOWN_SECONDS}s...\n")
        time.sleep(COOLDOWN_SECONDS)

        for idx, (users, spawn_rate) in enumerate(LOAD_LEVELS, start=1):
            csv_prefix = RESULTS_DIR / f"users_{users}" / "run"
            print(
                f"[{idx}/{len(LOAD_LEVELS)}] Running load level: "
                f"{users} users, spawn rate {spawn_rate}/s, duration {RUN_DURATION}..."
            )
            run_locust_step(
                users=users,
                spawn_rate=spawn_rate,
                duration=RUN_DURATION,
                csv_prefix=csv_prefix,
            )
            print(f"Saved CSV results to {csv_prefix}_stats.csv")
            if idx < len(LOAD_LEVELS):
                print(f"Cooling down for {COOLDOWN_SECONDS}s...\n")
                time.sleep(COOLDOWN_SECONDS)

        print("\nAll 5 benchmark runs completed.")
    finally:
        print("Stopping target server...")
        server_proc.terminate()
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_proc.kill()
            server_proc.wait()
        print("Target server stopped.")


if __name__ == "__main__":
    main()
