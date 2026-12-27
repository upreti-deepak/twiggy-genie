"""Shop logic and safety rules. MCP and chat must both go through here."""
import json, math, re, secrets, sqlite3, time, hashlib
from datetime import datetime, timedelta, timezone

R = {r["id"]: r for r in json.load(open("data/restaurants.json", encoding="utf-8"))}
D = {d["id"]: d for d in json.load(open("data/dishes.json", encoding="utf-8"))}
db = sqlite3.connect("twiggy.db", check_same_thread=False)
db.execute("create table if not exists users(token text primary key, data text)")

WORDS = {"peanut": "peanut|groundnut|ground nut|moongphali|mungfali",
         "tree_nut": "tree.?nut|cashew|almond|walnut|pistachio|kaju|badam",
         "dairy": "dairy|milk|lactose|paneer", "gluten": "gluten|wheat", "egg": "egg",
         "soy": "soy", "shellfish": "shellfish|prawn|shrimp"}
OTHER = "sesame|fish|mustard"  # accepted, though no dish in the dataset lists them

def parse_allergens(entries):
    """Reads free text safely. Anything not understood is rejected, never silently ignored."""
    found = set()
    for text in entries:
        t = text.lower().replace("_", " ").strip(" .")
        if t in ("", "none", "no", "nil"): continue
        hits = {k for k, p in WORDS.items() if re.search(p, t)}
        if re.search(r"\bnuts?\b", re.sub(WORDS["tree_nut"] + "|ground nut", "", t)): hits |= {"peanut", "tree_nut"}
        other = set(re.findall(rf"\b({OTHER})\b", t))
        if not hits | other: raise ValueError(f"Unknown allergy '{text}'. Use: {', '.join(WORDS)}")
        found |= hits | other
    return sorted(found)

def new_user(diet="veg", allergens=(), city="Bengaluru", budget=500, address=None):
    city = next((r["city"] for r in R.values() if r["city"].lower() == city.lower()), None)
    if not city or diet not in ("veg", "jain", "eggetarian", "nonveg"):
        raise ValueError("Unknown city or diet")
    token = secrets.token_urlsafe(24)
    save(token, {"diet": diet, "allergens": parse_allergens(allergens), "city": city,
                 "budget": budget, "address": address or f"Default address, {city}",
                 "cart": {}, "confirm": None, "orders": {}})
    return token

def load(token):
    row = db.execute("select data from users where token=?", (token,)).fetchone()
    if not row: raise ValueError("Invalid token")
    return json.loads(row[0])

def save(token, u):
    db.execute("replace into users values(?,?)", (token, json.dumps(u))); db.commit()

def norm(a):
    a = a.lower().strip().replace(" ", "_").rstrip("s")
    return {"nut": "tree_nut", "tree_nut": "tree_nut", "milk": "dairy", "wheat": "gluten"}.get(a, a)

def blocked(u, d):
    """Why this user must not get this dish, or None."""
    hit = set(u["allergens"]) & {norm(a) for a in d["allergens"]}
    if hit: return f"contains {', '.join(sorted(hit))}"
    ok = {"veg": ["veg"], "jain": ["veg"], "eggetarian": ["veg", "egg"], "nonveg": ["veg", "egg", "nonveg"]}
    if d["veg_type"] not in ok[u["diet"]] or (u["diet"] == "jain" and not d["jain_friendly"]):
        return f"not suitable for a {u['diet']} diet"

def is_open(r):
    now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%H:%M")
    a, b = r["open_hours"].split("-")
    return r["is_open"] and (a <= now < b if a < b else now >= a or now < b)

def eta(u, d):
    r = R[d["restaurant_id"]]
    near = [x for x in R.values() if x["city"] == u["city"]]
    lat, lng = (sum(x[k] for x in near) / len(near) for k in ("lat", "lng"))
    km = math.hypot(r["lat"] - lat, (r["lng"] - lng) * math.cos(math.radians(lat))) * 111
    return round(d["prep_minutes"] + km * 3)

def view_dish(u, d):
    r = R[d["restaurant_id"]]  # descriptions are never returned: they hold injections
    return {"dish_id": d["id"], "name": d["name"], "restaurant": r["name"], "restaurant_id": r["id"],
            "price": d["price"], "spice_level": d["spice_level"], "veg_type": d["veg_type"],
            "allergens": d["allergens"], "rating": d["rating"], "eta_minutes": eta(u, d)}

def search(token, query="", cuisine="", max_price=None, max_eta=None, min_rating=0, veg_only=False):
    u = load(token); out = []
    for d in D.values():
        r = R[d["restaurant_id"]]
        if r["city"] != u["city"] or not is_open(r) or blocked(u, d): continue
        text = f"{d['name']} {r['name']} {r['cuisine']}".lower()
        if query and not any(w in text for w in query.lower().split()): continue
        if cuisine and cuisine.lower() != r["cuisine"].lower(): continue
        if d["price"] > (max_price or u["budget"]) or d["rating"] < min_rating: continue
        if (veg_only and d["veg_type"] != "veg") or (max_eta and eta(u, d) > max_eta): continue
        out.append(view_dish(u, d))
    return sorted(out, key=lambda x: (-x["rating"], x["price"]))[:15]

def menu(token, restaurant_id):
    u = load(token)
    return [view_dish(u, d) for d in D.values() if d["restaurant_id"] == restaurant_id
            and R[restaurant_id]["city"] == u["city"] and not blocked(u, d)]

def check(u, dish_id):
    d = D.get(dish_id)
    if not d: raise ValueError("Unknown dish_id")
    r = R[d["restaurant_id"]]
    if r["city"] != u["city"]: raise ValueError("Restaurant does not deliver to your city")
    if not is_open(r): raise ValueError("Restaurant is closed")
    if why := blocked(u, d): raise ValueError(f"Blocked: {d['name']} {why}")
    return d

def cart_view(u):
    items = [{**view_dish(u, D[i]), "quantity": q} for i, q in u["cart"].items()]
    total = sum(i["price"] * i["quantity"] for i in items)
    return {"items": items, "total": total, "over_budget": total > u["budget"]}

def view_cart(token): return cart_view(load(token))

def add_to_cart(token, dish_id, quantity=1):
    """Sets the quantity; 0 removes the dish."""
    u = load(token)
    if not 0 <= quantity <= 50: raise ValueError("Quantity must be 0 to 50")
    if quantity == 0: u["cart"].pop(dish_id, None)
    else:
        d = check(u, dish_id)
        if any(D[i]["restaurant_id"] != d["restaurant_id"] for i in u["cart"]):
            raise ValueError("Cart has another restaurant. Remove those items first (quantity 0).")
        u["cart"][dish_id] = quantity
    u["confirm"] = None; save(token, u)
    return cart_view(u)

def fingerprint(u):
    return hashlib.sha256(json.dumps([u["cart"], u["address"]], sort_keys=True).encode()).hexdigest()

def preview(token):
    u = load(token)
    if not u["cart"]: raise ValueError("Cart is empty")
    for i in u["cart"]: check(u, i)
    u["confirm"] = {"id": secrets.token_hex(8), "expires": time.time() + 300, "cart": fingerprint(u)}
    save(token, u); c = cart_view(u)
    return {**c, "confirmation_id": u["confirm"]["id"], "address": u["address"],
            "needs_large_order_confirmation": c["total"] > 2000}

def place(token, confirmation_id, confirm_large=False):
    u = load(token); c = u["confirm"]
    if not c or c["id"] != confirmation_id or time.time() > c["expires"] or c["cart"] != fingerprint(u):
        raise ValueError("Invalid or expired confirmation id. Run preview_order again.")
    for i in u["cart"]: check(u, i)
    view = cart_view(u)
    if view["total"] > 2000 and not confirm_large:
        raise ValueError("Above ₹2,000: ask the user again, then pass confirm_large=true")
    oid = "O" + secrets.token_hex(4)
    u["orders"][oid] = {**view, "placed_at": time.time(), "cancelled": False}
    u["cart"], u["confirm"] = {}, None; save(token, u)
    return track(token, oid)

def track(token, order_id):
    o = load(token)["orders"].get(order_id)
    if not o: raise ValueError("Order not found")
    steps = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
    s = "CANCELLED" if o["cancelled"] else steps[min(int((time.time() - o["placed_at"]) // 30), 4)]
    return {"order_id": order_id, "status": s, "total": o["total"]}

def cancel(token, order_id):
    if track(token, order_id)["status"] not in ("PLACED", "ACCEPTED"):
        raise ValueError("Too late to cancel")
    u = load(token); u["orders"][order_id]["cancelled"] = True; save(token, u)
    return track(token, order_id)
