import random
from locust import HttpUser, between, task


class CatalogUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(6)
    def list_items(self) -> None:
        page = random.randint(1, 25)
        with self.client.get(
            f"/items?page={page}&limit=20",
            name="GET /items",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected status 200, got {response.status_code}")
                return
            try:
                data = response.json()
            except ValueError as exc:
                response.failure(f"Invalid JSON payload: {exc}")
                return
            if not isinstance(data.get("items"), list) or data.get("total") != 500:
                response.failure("Unexpected /items payload structure")
            else:
                response.success()

    @task(3)
    def get_item_detail(self) -> None:
        item_id = random.randint(1, 500)
        with self.client.get(
            f"/items/{item_id}",
            name="GET /items/[id]",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected status 200, got {response.status_code}")
                return
            try:
                data = response.json()
            except ValueError as exc:
                response.failure(f"Invalid JSON payload: {exc}")
                return
            item = data.get("item")
            if not isinstance(item, dict) or item.get("id") != item_id:
                response.failure("Unexpected /items/[id] payload structure")
            else:
                response.success()

    @task(1)
    def get_summary_report(self) -> None:
        with self.client.get(
            "/reports/summary",
            name="GET /reports/summary",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected status 200, got {response.status_code}")
                return
            try:
                data = response.json()
            except ValueError as exc:
                response.failure(f"Invalid JSON payload: {exc}")
                return
            if data.get("total_items") != 500 or "by_category" not in data:
                response.failure("Unexpected /reports/summary payload structure")
            else:
                response.success()
