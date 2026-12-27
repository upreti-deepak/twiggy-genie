# Architecture
```mermaid
flowchart LR
  B[Browser] --> W[app/web.py: login + Genie]
  W <--> G[Gemini]
  W --> M[/mcp: app/main.py]
  X[External MCP client] --> M
  M --> S[app/store.py: rules]
  S --> D[(SQLite + data/*.json)]
  B -->|cart panel| S
```

## Data model
- `accounts(email, salt, hash, token)`: passwords are hashed with scrypt.
- `users(token, data)`: JSON with diet, allergens, city, budget, address, cart, pending confirmation and orders.
- Restaurants and dishes are read-only, loaded from `data/` into memory.

## Safety
- All rules are in `store.py`, shared by chat and external clients.
- Diet and allergens are checked at search, add, preview and place.
- A confirmation id is tied to the cart and address, lasts 5 minutes and works once.
- Genie's model is not given `place_order`; code calls it after the user types yes.
- Restaurant descriptions are never sent to the model.

## Trade-offs
- SQLite and JSON columns: quick to build, but not durable on a free host and not a normalised schema.
- One service for UI, API and MCP: simple to deploy, but they scale together.
- ETA assumes the user is at the city centre.
- Order status is calculated from elapsed time (30 s per step), so no background worker.
- Chat memory is in process and lost on restart.
- External MCP clients must ask their own user before `place_order`.
- Allergies mentioned only in chat rely on the model; profile allergies are enforced.

## Next
Postgres, editable profile, live order updates, then re-run the evals.
