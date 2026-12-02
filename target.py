import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOST = "127.0.0.1"
PORT = 8000

WORKERS = 8
DELAY_ITEMS = 0.04
DELAY_ITEM_DETAIL = 0.05
DELAY_REPORT_SUMMARY = 0.15
DATASET_SIZE = 500

gate = threading.Semaphore(WORKERS)

CATEGORIES = ["electronics", "books", "home", "sports", "office"]

ITEMS = [
    {
        "id": idx,
        "name": f"Product {idx:03d}",
        "category": CATEGORIES[idx % len(CATEGORIES)],
        "price": round(9.99 + (idx * 1.37) % 190.0, 2),
        "in_stock": (idx % 7) != 0,
    }
    for idx in range(1, DATASET_SIZE + 1)
]
ITEMS_BY_ID = {item["id"]: item for item in ITEMS}


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 256


class TargetHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        try:
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/health":
            self._send_json(
                200,
                {
                    "status": "ok",
                    "workers": WORKERS,
                    "dataset_size": DATASET_SIZE,
                },
            )
            return

        if path == "/items":
            with gate:
                time.sleep(DELAY_ITEMS)
                try:
                    page = max(1, int(query.get("page", ["1"])[0]))
                    limit = max(1, min(50, int(query.get("limit", ["20"])[0])))
                except ValueError:
                    self._send_json(400, {"error": "Invalid pagination parameters"})
                    return
                start = (page - 1) * limit
                end = start + limit
                slice_items = ITEMS[start:end]
                self._send_json(
                    200,
                    {
                        "page": page,
                        "limit": limit,
                        "total": DATASET_SIZE,
                        "items": slice_items,
                    },
                )
            return

        if path.startswith("/items/"):
            raw_id = path[len("/items/"):]
            with gate:
                time.sleep(DELAY_ITEM_DETAIL)
                if not raw_id.isdigit():
                    self._send_json(404, {"error": "Item not found"})
                    return
                item_id = int(raw_id)
                item = ITEMS_BY_ID.get(item_id)
                if item is None:
                    self._send_json(404, {"error": "Item not found"})
                    return
                self._send_json(200, {"item": item})
            return

        if path == "/reports/summary":
            with gate:
                time.sleep(DELAY_REPORT_SUMMARY)
                total_value = round(sum(i["price"] for i in ITEMS), 2)
                in_stock_count = sum(1 for i in ITEMS if i["in_stock"])
                by_category = {}
                for item in ITEMS:
                    cat = item["category"]
                    by_category[cat] = by_category.get(cat, 0) + 1
                self._send_json(
                    200,
                    {
                        "total_items": DATASET_SIZE,
                        "in_stock": in_stock_count,
                        "out_of_stock": DATASET_SIZE - in_stock_count,
                        "total_inventory_value": total_value,
                        "avg_price": round(total_value / DATASET_SIZE, 2),
                        "by_category": by_category,
                    },
                )
            return

        self._send_json(404, {"error": "Endpoint not found", "path": path})

    def log_message(self, format: str, *args) -> None:
        pass


def main() -> None:
    weighted_service = (
        0.6 * DELAY_ITEMS
        + 0.3 * DELAY_ITEM_DETAIL
        + 0.1 * DELAY_REPORT_SUMMARY
    )
    server = ReusableThreadingHTTPServer((HOST, PORT), TargetHandler)
    print(f"Listening on http://{HOST}:{PORT}")
    print(
        f"Workers: {WORKERS} | Dataset: {DATASET_SIZE} items | "
        f"Weighted service time: {weighted_service * 1000:.1f} ms | "
        f"Theoretical max capacity: {WORKERS / weighted_service:.1f} req/s"
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
