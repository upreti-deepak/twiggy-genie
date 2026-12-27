# Architecture
    Browser -> app/web.py (Genie + Gemini) -> /mcp (app/main.py) -> app/store.py -> SQLite + data/
    External MCP clients -------------------> /mcp

- All rules live in `store.py`, so chat and external clients get the same checks.
- Diet and allergens are checked at search, add, preview and place.
- A confirmation id is tied to the user's cart and address, lasts 5 minutes, works once.
- Genie's model is not given `place_order`; code calls it after the user types yes.
- Orders above ₹2,000 need a second confirmation in Genie.
- Restaurant descriptions are never sent to the model (prompt injection).
- External MCP clients are responsible for asking their user before `place_order`.
