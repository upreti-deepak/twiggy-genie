# Twiggy Genie
Food ordering through an authenticated MCP server and a chat agent (Python, FastAPI, Gemini).

Live: https://twiggy-genie-y6p5.onrender.com (free host: the first visit can be slow)

## Test login
`demo@twiggy.test` / `demo12345` (Bengaluru, veg, peanut allergy). Recreated on restart.
Other accounts can be lost when the server restarts.

## Setup
    python -m venv venv
    venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env         # macOS/Linux: cp; then add your key
    uvicorn app.main:app
The app calls its own `/mcp` on port 8000; if you use another port, set `PORT`.

## MCP
Streamable HTTP at `/mcp`, header `Authorization: Bearer <token>`.

    POST /api/eval/token
    {"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}

Tools: search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order.
Tested with MCP Inspector on the live server: add_to_cart, preview_order, place_order, track_order; a fake confirmation id was rejected.

## Feature status
| Feature | Status |
|---|---|
| Sign up, log in, profile at sign-up | Done; profile cannot be edited later, no logout |
| Search, menus, carts, ETA, order lifecycle | Done through MCP tools; no separate REST API for these |
| MCP server, 8 tools, per-user auth | Done |
| Genie chat, cart panel, yes before ordering | Done |
| Allergy, diet, closed-restaurant, confirmation checks | Done in code |
| Extra confirmation above Rs 2,000 | In code; its sample intent failed in the last eval |
| Streaming | Tool calls only; reply text arrives whole |
| Preference memory, live order push, voice | Not built |
| Bonus: Hinglish | Works in manual testing |

## Evals and tests
    python -m evals.run
    pip install pytest && python -m pytest

Last complete run (gemini-flash-lite-latest, 40 intents): 35 passed as scored, 32 strict,
0 constraint violations, 4.7 tool calls and 10.7 s average, 455590/4622 tokens, free tier.
Search, step-limit, scoring, timeout and allergy-parsing changes came later and are not measured.
The live demo uses gemini-3.1-flash-lite.

## AI usage log
Claude (Anthropic) wrote most of the code and documents, and helped debug.
I set up the repo and hosting, ran the code, ran the evals, tested the app and MCP server, and reported the errors that were then fixed.
