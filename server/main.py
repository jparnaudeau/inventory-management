import math
import threading
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    category: str
    unit_cost: float

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@app.get("/api/reports/quarterly")
def get_quarterly_reports():
    """Get quarterly performance reports"""
    # Calculate quarterly statistics from orders
    quarters = {}

    for order in orders:
        order_date = order.get('order_date', '')
        # Determine quarter
        if '2025-01' in order_date or '2025-02' in order_date or '2025-03' in order_date:
            quarter = 'Q1-2025'
        elif '2025-04' in order_date or '2025-05' in order_date or '2025-06' in order_date:
            quarter = 'Q2-2025'
        elif '2025-07' in order_date or '2025-08' in order_date or '2025-09' in order_date:
            quarter = 'Q3-2025'
        elif '2025-10' in order_date or '2025-11' in order_date or '2025-12' in order_date:
            quarter = 'Q4-2025'
        else:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends():
    """Get month-over-month trends"""
    months = {}

    for order in orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        month = order_date[:7]  # Gets YYYY-MM

        if month not in months:
            months[month] = {
                'month': month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[month]['order_count'] += 1
        months[month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

# ---------------------------------------------------------------------------
# Restocking: budget-constrained recommendations and submitted restock orders
# ---------------------------------------------------------------------------

# Supplier lead time per item category, in days (demo values).
LEAD_TIME_DAYS_BY_CATEGORY = {
    'Sensors': 7,
    'Power Supplies': 10,
    'Controllers': 14,
    'Circuit Boards': 14,
    'Actuators': 21,
    'Mechanical Parts': 5,
}
DEFAULT_LEAD_TIME_DAYS = 10

# Lower rank = restocked first.
TREND_PRIORITY = {'increasing': 0, 'stable': 1, 'decreasing': 2}

# Submitted restock orders live in memory only, like the rest of the demo data:
# they are lost when the server restarts.
restock_orders: List[dict] = []
# Sync routes run in a thread pool: the lock keeps order ids unique when two
# orders are submitted at the same time.
restock_orders_lock = threading.Lock()


def get_lead_time_days(category: str) -> int:
    return LEAD_TIME_DAYS_BY_CATEGORY.get(category, DEFAULT_LEAD_TIME_DAYS)


def _growth_rate(forecast: dict) -> float:
    current = forecast['current_demand']
    if current <= 0:
        # No current demand: any forecasted demand is treated as maximal growth.
        return math.inf if forecast['forecasted_demand'] > 0 else 0.0
    return (forecast['forecasted_demand'] - current) / current


def recommend_restock(forecasts: list, budget: float) -> dict:
    """Recommend restock quantities from demand forecasts within a budget.

    Items are ranked by trend (increasing, then stable, then decreasing) and,
    within a trend, by demand growth rate (highest first). The target quantity
    of each item is its forecasted demand for the period.

    The budget is filled greedily in that order. An item that does not fit
    entirely is taken partially (as many whole units as the remaining budget
    allows), and the loop keeps going: a cheaper item further down the list
    may still fit in what is left.

    Every item is returned, including those with a recommended quantity of 0,
    so the user can still add them manually.
    """
    ranked = sorted(
        forecasts,
        key=lambda f: (TREND_PRIORITY.get(f['trend'], len(TREND_PRIORITY)), -_growth_rate(f)),
    )

    # Work in integer cents: float division can lose a unit
    # (e.g. 0.3 / 0.1 == 2.999...), which would under-fill the budget.
    remaining_cents = round(budget * 100)
    items = []
    for rank, forecast in enumerate(ranked, start=1):
        unit_cost = forecast['unit_cost']
        unit_cents = round(unit_cost * 100)
        target = forecast['forecasted_demand']
        # A free item never consumes budget, so its whole target fits.
        affordable = remaining_cents // unit_cents if unit_cents > 0 else target
        quantity = max(0, min(target, affordable))
        remaining_cents -= quantity * unit_cents
        line_cost = round(quantity * unit_cents / 100, 2)
        items.append({
            'sku': forecast['item_sku'],
            'name': forecast['item_name'],
            'category': forecast['category'],
            'trend': forecast['trend'],
            'current_demand': forecast['current_demand'],
            'forecasted_demand': target,
            'unit_cost': unit_cost,
            'recommended_quantity': quantity,
            'line_cost': line_cost,
            'lead_time_days': get_lead_time_days(forecast['category']),
            'priority_rank': rank,
        })

    total_cost = round(sum(item['line_cost'] for item in items), 2)
    # Budget needed to cover all forecasted demand: upper bound of the UI slider.
    max_budget = round(sum(f['forecasted_demand'] * f['unit_cost'] for f in forecasts), 2)
    return {
        'budget': budget,
        'max_budget': max_budget,
        'total_cost': total_cost,
        'remaining_budget': round(budget - total_cost, 2),
        'items': items,
    }


class RestockRecommendation(BaseModel):
    sku: str
    name: str
    category: str
    trend: str
    current_demand: int
    forecasted_demand: int
    unit_cost: float
    recommended_quantity: int
    line_cost: float
    lead_time_days: int
    priority_rank: int


class RestockRecommendationResponse(BaseModel):
    budget: float
    max_budget: float
    total_cost: float
    remaining_budget: float
    items: List[RestockRecommendation]


class RestockOrderItemRequest(BaseModel):
    sku: str
    quantity: int


class CreateRestockOrderRequest(BaseModel):
    # The budget is chosen by the user in the browser: checking the total
    # against it only guarantees the order is consistent with that choice,
    # it is not a spending limit enforced by the server.
    # Finiteness and sign are checked in the route, not with Field constraints:
    # a rejected NaN would be echoed back in the 422 body, which cannot be
    # serialized to JSON and turns into a 500.
    budget: float
    items: List[RestockOrderItemRequest]


class RestockOrderLine(BaseModel):
    sku: str
    name: str
    category: str
    quantity: int
    unit_cost: float
    line_cost: float
    lead_time_days: int


class RestockOrder(BaseModel):
    id: str
    order_number: str
    submitted_at: str
    items: List[RestockOrderLine]
    total_cost: float
    budget: float
    lead_time_days: int
    expected_delivery: str
    status: str


@app.get("/api/restocking/recommendations", response_model=RestockRecommendationResponse)
def get_restocking_recommendations(budget: float = Query(..., ge=0, allow_inf_nan=False)):
    """Recommend items to restock from demand forecasts within the given budget"""
    return recommend_restock(demand_forecasts, budget)


@app.post("/api/restocking/orders", response_model=RestockOrder, status_code=201)
def create_restocking_order(request: CreateRestockOrderRequest):
    """Submit a restocking order"""
    if not math.isfinite(request.budget) or request.budget < 0:
        raise HTTPException(status_code=400, detail="Budget must be a finite, non-negative number")
    if not request.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    forecasts_by_sku = {f['item_sku']: f for f in demand_forecasts}
    seen_skus = set()
    lines = []
    for item in request.items:
        forecast = forecasts_by_sku.get(item.sku)
        if forecast is None:
            raise HTTPException(status_code=400, detail=f"Unknown SKU: {item.sku}")
        if item.sku in seen_skus:
            raise HTTPException(status_code=400, detail=f"Duplicate SKU: {item.sku}")
        seen_skus.add(item.sku)
        if item.quantity < 1:
            raise HTTPException(status_code=400, detail=f"Quantity must be at least 1 for SKU {item.sku}")
        # Prices come from the server-side forecast data, never from the client.
        lines.append({
            'sku': item.sku,
            'name': forecast['item_name'],
            'category': forecast['category'],
            'quantity': item.quantity,
            'unit_cost': forecast['unit_cost'],
            'line_cost': round(item.quantity * forecast['unit_cost'], 2),
            'lead_time_days': get_lead_time_days(forecast['category']),
        })

    total_cost = round(sum(line['line_cost'] for line in lines), 2)
    if total_cost > request.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Order total {total_cost} exceeds budget {request.budget}",
        )

    # The order ships complete, so it arrives with its slowest item.
    lead_time_days = max(line['lead_time_days'] for line in lines)
    submitted_at = datetime.now().replace(microsecond=0)
    with restock_orders_lock:
        order_number = len(restock_orders) + 1
        order = {
            'id': str(order_number),
            'order_number': f"RST-{order_number:04d}",
            'submitted_at': submitted_at.isoformat(),
            'items': lines,
            'total_cost': total_cost,
            'budget': request.budget,
            'lead_time_days': lead_time_days,
            'expected_delivery': (submitted_at + timedelta(days=lead_time_days)).isoformat(),
            'status': 'Submitted',
        }
        restock_orders.append(order)
    return order


@app.get("/api/restocking/orders", response_model=List[RestockOrder])
def get_restocking_orders():
    """Get submitted restocking orders, most recent first"""
    return list(reversed(restock_orders))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
