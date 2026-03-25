from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI(
    title="QuickBite API",
    description="Food Delivery Backend using FastAPI",
    version="1.0.0"
)

# ------------------ HOME ------------------
@app.get("/")
def home():
    return {"message": "Welcome to QuickBite Food Delivery API"}


# ------------------ DATA ------------------
menu = [
    {"id": 1, "name": "Margherita Pizza", "price": 250, "category": "Pizza", "is_available": True},
    {"id": 2, "name": "Veg Burger", "price": 120, "category": "Burger", "is_available": True},
    {"id": 3, "name": "Coke", "price": 50, "category": "Drink", "is_available": True},
    {"id": 4, "name": "Brownie", "price": 90, "category": "Dessert", "is_available": False},
    {"id": 5, "name": "Pepperoni Pizza", "price": 350, "category": "Pizza", "is_available": True},
    {"id": 6, "name": "Fries", "price": 80, "category": "Snack", "is_available": True}
]

orders = []
order_counter = 1
cart = []


# ------------------ GET APIs ------------------

@app.get("/menu")
def get_menu():
    return {"total": len(menu), "items": menu}


@app.get("/menu/summary")  # MUST be above /menu/{item_id}
def menu_summary():
    available = [item for item in menu if item["is_available"]]
    unavailable = [item for item in menu if not item["is_available"]]
    categories = list(set([item["category"] for item in menu]))

    return {
        "total": len(menu),
        "available": len(available),
        "unavailable": len(unavailable),
        "categories": categories
    }


@app.get("/menu/filter")
def filter_menu(
    category: Optional[str] = None,
    max_price: Optional[int] = None,
    is_available: Optional[bool] = None
):
    filtered = menu

    if category:
        filtered = [item for item in filtered if item["category"].lower() == category.lower()]

    if max_price:
        filtered = [item for item in filtered if item["price"] <= max_price]

    if is_available is not None:
        filtered = [item for item in filtered if item["is_available"] == is_available]

    return {"total": len(filtered), "items": filtered}


@app.get("/menu/search")
def search_menu(query: str):
    return {"results": [item for item in menu if query.lower() in item["name"].lower()]}


@app.get("/menu/sort")
def sort_menu(by: str = "price"):
    return {"items": sorted(menu, key=lambda x: x.get(by, 0))}


@app.get("/menu/paginate")
def paginate_menu(page: int = 1, limit: int = 2):
    start = (page - 1) * limit
    end = start + limit
    return {"page": page, "items": menu[start:end]}


@app.get("/menu/advanced")
def advanced_menu(
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    page: int = 1,
    limit: int = 2
):
    result = menu

    if search:
        result = [item for item in result if search.lower() in item["name"].lower()]

    if sort_by:
        result = sorted(result, key=lambda x: x.get(sort_by, 0))

    start = (page - 1) * limit
    end = start + limit

    return {"total": len(result), "items": result[start:end]}


@app.get("/menu/{item_id}")
def get_item(item_id: int):
    for item in menu:
        if item["id"] == item_id:
            return item
    return {"error": "Item not found"}


@app.get("/orders")
def get_orders():
    return {"total_orders": len(orders), "orders": orders}


# ------------------ PYDANTIC ------------------

class OrderRequest(BaseModel):
    customer_name: str = Field(min_length=2)
    item_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=20)
    delivery_address: str = Field(min_length=10)
    order_type: str = "delivery"


# ------------------ HELPERS ------------------

def find_menu_item(item_id):
    for item in menu:
        if item["id"] == item_id:
            return item
    return None


def calculate_bill(price, quantity, order_type="delivery"):
    total = price * quantity
    if order_type == "delivery":
        total += 30
    return total


# ------------------ ORDER APIs ------------------

@app.post("/orders")
def create_order(order: OrderRequest):
    global order_counter

    item = find_menu_item(order.item_id)

    if not item:
        return {"error": "Item not found"}

    if not item["is_available"]:
        return {"error": "Item not available"}

    total_price = calculate_bill(item["price"], order.quantity, order.order_type)

    new_order = {
        "order_id": order_counter,
        "customer_name": order.customer_name,
        "item": item["name"],
        "quantity": order.quantity,
        "total_price": total_price,
        "delivery_address": order.delivery_address,
        "order_type": order.order_type
    }

    orders.append(new_order)
    order_counter += 1

    return {"message": "Order placed successfully", "order": new_order}


# ------------------ CRUD MENU ------------------

@app.post("/menu")
def add_menu_item(item: dict):
    menu.append(item)
    return {"message": "Item added", "item": item}


@app.put("/menu/{item_id}")
def update_menu_item(item_id: int, updated_item: dict):
    for i in range(len(menu)):
        if menu[i]["id"] == item_id:
            menu[i].update(updated_item)
            return {"message": "Item updated", "item": menu[i]}
    return {"error": "Item not found"}


@app.delete("/menu/{item_id}")
def delete_menu_item(item_id: int):
    for item in menu:
        if item["id"] == item_id:
            menu.remove(item)
            return {"message": "Item deleted"}
    return {"error": "Item not found"}


# ------------------ CART ------------------

@app.post("/cart")
def add_to_cart(item_id: int, quantity: int):
    item = find_menu_item(item_id)

    if not item:
        return {"error": "Item not found"}

    cart.append({
        "item_id": item_id,
        "name": item["name"],
        "quantity": quantity,
        "price": item["price"]
    })

    return {"message": "Added to cart", "cart": cart}


@app.get("/cart")
def view_cart():
    total = sum(item["price"] * item["quantity"] for item in cart)
    return {"cart": cart, "total": total}


@app.delete("/cart")
def clear_cart():
    cart.clear()
    return {"message": "Cart cleared"}


# ------------------ CHECKOUT ------------------

@app.post("/cart/checkout")
def checkout():
    global order_counter

    if not cart:
        return {"error": "Cart is empty"}

    total = sum(item["price"] * item["quantity"] for item in cart)

    new_order = {
        "order_id": order_counter,
        "items": cart.copy(),
        "total_price": total
    }

    orders.append(new_order)
    order_counter += 1
    cart.clear()

    return {"message": "Order placed from cart", "order": new_order}