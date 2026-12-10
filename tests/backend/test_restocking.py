"""
Tests for restocking API endpoints and the recommendation algorithm.
"""
from datetime import datetime, timedelta

import pytest

import main
from main import recommend_restock


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders are stored in memory: reset them around each test."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


def make_forecast(sku, trend, current, forecasted, unit_cost, category="Sensors"):
    return {
        "id": sku,
        "item_sku": sku,
        "item_name": f"Item {sku}",
        "current_demand": current,
        "forecasted_demand": forecasted,
        "trend": trend,
        "period": "Next 30 days",
        "category": category,
        "unit_cost": unit_cost,
    }


class TestRecommendRestock:
    """Test suite for the recommend_restock pure function."""

    def test_priority_order_trend_then_growth(self):
        """Test that items are ranked by trend, then by growth rate."""
        forecasts = [
            make_forecast("DEC", "decreasing", 100, 80, 1.0),
            make_forecast("STB", "stable", 100, 101, 1.0),
            make_forecast("INC-LOW", "increasing", 100, 110, 1.0),
            make_forecast("INC-HIGH", "increasing", 100, 150, 1.0),
        ]
        result = recommend_restock(forecasts, 0)

        skus = [item["sku"] for item in result["items"]]
        assert skus == ["INC-HIGH", "INC-LOW", "STB", "DEC"]
        assert [item["priority_rank"] for item in result["items"]] == [1, 2, 3, 4]

    def test_zero_budget_selects_nothing(self):
        """Test that a zero budget recommends no quantity but returns all items."""
        forecasts = [make_forecast("A", "increasing", 10, 20, 5.0)]
        result = recommend_restock(forecasts, 0)

        assert len(result["items"]) == 1
        assert result["items"][0]["recommended_quantity"] == 0
        assert result["total_cost"] == 0
        assert result["remaining_budget"] == 0

    def test_partial_quantity_when_item_does_not_fit(self):
        """Test that an item is taken partially when the budget runs short."""
        forecasts = [make_forecast("A", "increasing", 10, 20, 10.0)]
        result = recommend_restock(forecasts, 55)

        item = result["items"][0]
        assert item["recommended_quantity"] == 5
        assert item["line_cost"] == 50
        assert result["remaining_budget"] == 5

    def test_cheaper_item_fills_leftover_budget(self):
        """Test that the loop continues after a partial item."""
        forecasts = [
            make_forecast("EXPENSIVE", "increasing", 10, 20, 100.0),
            make_forecast("CHEAP", "stable", 10, 10, 3.0),
        ]
        result = recommend_restock(forecasts, 250)

        by_sku = {item["sku"]: item for item in result["items"]}
        assert by_sku["EXPENSIVE"]["recommended_quantity"] == 2
        # 50 left after 2 x 100: the full target of 10 x 3 = 30 still fits
        assert by_sku["CHEAP"]["recommended_quantity"] == 10
        assert result["total_cost"] <= 250

    def test_max_budget_covers_all_demand(self):
        """Test that a budget equal to max_budget covers all forecasted demand."""
        forecasts = [
            make_forecast("A", "increasing", 10, 20, 2.5),
            make_forecast("B", "decreasing", 30, 15, 7.0),
        ]
        max_budget = recommend_restock(forecasts, 0)["max_budget"]
        result = recommend_restock(forecasts, max_budget)

        for item in result["items"]:
            assert item["recommended_quantity"] == item["forecasted_demand"]
        assert abs(result["total_cost"] - max_budget) < 0.01

    def test_float_precision_does_not_lose_a_unit(self):
        """Test that 0.30 of budget buys 3 items at 0.10 (0.3 / 0.1 < 3 in floats)."""
        forecasts = [make_forecast("A", "increasing", 1, 10, 0.1)]
        result = recommend_restock(forecasts, 0.3)

        assert result["items"][0]["recommended_quantity"] == 3
        assert result["remaining_budget"] == 0

    def test_lead_time_by_category(self):
        """Test lead times come from the category map, with a default."""
        forecasts = [
            make_forecast("ACT", "stable", 1, 1, 1.0, category="Actuators"),
            make_forecast("UNK", "stable", 1, 1, 1.0, category="Unknown"),
        ]
        by_sku = {i["sku"]: i for i in recommend_restock(forecasts, 0)["items"]}

        assert by_sku["ACT"]["lead_time_days"] == main.LEAD_TIME_DAYS_BY_CATEGORY["Actuators"]
        assert by_sku["UNK"]["lead_time_days"] == main.DEFAULT_LEAD_TIME_DAYS


class TestRestockingEndpoints:
    """Test suite for restocking-related endpoints."""

    def test_demand_forecasts_include_cost_and_category(self, client):
        """Test that demand forecasts now expose unit_cost and category."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["category"], str)

    def test_get_recommendations(self, client):
        """Test getting recommendations within a budget."""
        response = client.get("/api/restocking/recommendations?budget=25000")
        assert response.status_code == 200

        data = response.json()
        assert data["budget"] == 25000
        assert data["total_cost"] <= 25000
        assert abs(data["remaining_budget"] - (25000 - data["total_cost"])) < 0.01
        assert data["max_budget"] > 25000

        forecasts = client.get("/api/demand").json()
        assert len(data["items"]) == len(forecasts)

        for item in data["items"]:
            for field in ("sku", "name", "category", "trend", "unit_cost",
                          "recommended_quantity", "line_cost", "lead_time_days",
                          "priority_rank"):
                assert field in item
            assert 0 <= item["recommended_quantity"] <= item["forecasted_demand"]
            expected_line = item["recommended_quantity"] * item["unit_cost"]
            assert abs(item["line_cost"] - expected_line) < 0.01

    def test_get_recommendations_negative_budget(self, client):
        """Test that a negative budget is rejected."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 422

    @pytest.mark.parametrize("budget", ["inf", "nan"])
    def test_get_recommendations_non_finite_budget(self, client, budget):
        """Test that infinite or NaN budgets are rejected instead of crashing."""
        response = client.get(f"/api/restocking/recommendations?budget={budget}")
        assert response.status_code == 422

    def test_get_recommendations_missing_budget(self, client):
        """Test that the budget parameter is required."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 422

    def test_create_order(self, client):
        """Test submitting a restocking order."""
        payload = {
            "budget": 10000,
            "items": [
                {"sku": "WDG-001", "quantity": 100},   # Mechanical Parts
                {"sku": "SNR-420", "quantity": 10},    # Sensors
            ],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert len(order["items"]) == 2

        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        expected_total = sum(
            line["quantity"] * forecasts[line["sku"]]["unit_cost"]
            for line in payload["items"]
        )
        assert abs(order["total_cost"] - expected_total) < 0.01

        # The order lead time is the slowest line's lead time.
        assert order["lead_time_days"] == max(l["lead_time_days"] for l in order["items"])
        submitted = datetime.fromisoformat(order["submitted_at"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert expected - submitted == timedelta(days=order["lead_time_days"])

    def test_create_order_unknown_sku(self, client):
        """Test that an unknown SKU is rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]},
        )
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    def test_create_order_duplicate_sku(self, client):
        """Test that the same SKU twice in one order is rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 1000, "items": [
                {"sku": "GSK-203", "quantity": 1},
                {"sku": "GSK-203", "quantity": 2},
            ]},
        )
        assert response.status_code == 400
        assert "duplicate sku" in response.json()["detail"].lower()

    @pytest.mark.parametrize("budget", ["NaN", "Infinity", "-1"])
    def test_create_order_invalid_budget(self, client, budget):
        """Test that negative or non-finite budgets cannot bypass the budget check."""
        response = client.post(
            "/api/restocking/orders",
            content='{"budget": %s, "items": [{"sku": "MTR-304", "quantity": 1}]}' % budget,
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 400
        assert client.get("/api/restocking/orders").json() == []

    def test_create_order_zero_quantity(self, client):
        """Test that a quantity below 1 is rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 1000, "items": [{"sku": "WDG-001", "quantity": 0}]},
        )
        assert response.status_code == 400

    def test_create_order_empty_items(self, client):
        """Test that an order without items is rejected."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 400

    def test_create_order_over_budget(self, client):
        """Test that an order exceeding the budget is rejected."""
        response = client.post(
            "/api/restocking/orders",
            json={"budget": 100, "items": [{"sku": "MTR-304", "quantity": 1}]},
        )
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking/orders").json() == []

    def test_get_orders_most_recent_first(self, client):
        """Test that submitted orders are listed, most recent first."""
        assert client.get("/api/restocking/orders").json() == []

        for quantity in (1, 2):
            client.post(
                "/api/restocking/orders",
                json={"budget": 1000, "items": [{"sku": "GSK-203", "quantity": quantity}]},
            )

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        data = response.json()
        assert [o["order_number"] for o in data] == ["RST-0002", "RST-0001"]
