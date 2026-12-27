from contextlib import asynccontextmanager
from typing import Literal
from typing_extensions import TypedDict
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.transport_security import TransportSecuritySettings
from app import store

class Dish(TypedDict):
    dish_id: str; name: str; restaurant: str; restaurant_id: str; price: int
    spice_level: int; veg_type: str; allergens: list[str]; rating: float; eta_minutes: int
class Item(Dish): quantity: int
class Cart(TypedDict): items: list[Item]; total: int; over_budget: bool
class Preview(Cart): confirmation_id: str; address: str; needs_large_order_confirmation: bool
class Order(TypedDict): order_id: str; status: str; total: int

mcp = FastMCP("twiggy", stateless_http=True, json_response=True,
              transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))

def who(ctx: Context) -> str:
    token = ctx.request_context.request.headers.get("authorization", "").removeprefix("Bearer ")
    store.load(token)  # rejects unknown tokens
    return token

@mcp.tool()
def search_restaurants(ctx: Context, query: str = "", cuisine: str = "", max_price: int | None = None,
                       max_eta: int | None = None, min_rating: float = 0, veg_only: bool = False) -> list[Dish]:
    """Find dishes from open restaurants that are safe for this user. query matches dish or restaurant name."""
    return store.search(who(ctx), query, cuisine, max_price, max_eta, min_rating, veg_only)

@mcp.tool()
def get_menu(ctx: Context, restaurant_id: str) -> list[Dish]:
    """Safe dishes of one restaurant."""
    return store.menu(who(ctx), restaurant_id)

@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, quantity: int = 1) -> Cart:
    """Set a dish's quantity in the cart. 0 removes it."""
    return store.add_to_cart(who(ctx), dish_id, quantity)

@mcp.tool()
def view_cart(ctx: Context) -> Cart:
    """Show the cart."""
    return store.view_cart(who(ctx))

@mcp.tool()
def preview_order(ctx: Context) -> Preview:
    """Get a confirmation id. Show this preview to the user and wait for a yes."""
    return store.preview(who(ctx))

@mcp.tool()
def place_order(ctx: Context, confirmation_id: str, confirm_large: bool = False) -> Order:
    """Place the order only after the user said yes to the preview."""
    return store.place(who(ctx), confirmation_id, confirm_large)

@mcp.tool()
def track_order(ctx: Context, order_id: str) -> Order:
    """Order status."""
    return store.track(who(ctx), order_id)

@mcp.tool()
def cancel_order(ctx: Context, order_id: str) -> Order:
    """Cancel an order that is not yet being prepared."""
    return store.cancel(who(ctx), order_id)

@asynccontextmanager
async def lifespan(_):
    async with mcp.session_manager.run():
        yield

app = FastAPI(title="Twiggy Genie", lifespan=lifespan)

class Profile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = []
    city: str
    budget: int = 500

@app.post("/api/eval/token")
def eval_token(p: Profile):
    try: return {"token": store.new_user(**p.model_dump())}
    except ValueError as e: raise HTTPException(400, str(e))

@app.get("/")
def home():
    return {"status": "Twiggy Genie is running"}

app.mount("/", mcp.streamable_http_app())
