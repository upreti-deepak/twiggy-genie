# Twiggy Genie
Food ordering through an MCP server and a chat agent.
Live: https://twiggy-genie-y6p5.onrender.com

## Run
    pip install -r requirements.txt
    uvicorn app.main:app
Set `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`) in `.env`.

## MCP
Endpoint: `/mcp` (Streamable HTTP), header `Authorization: Bearer <token>`.
Get a test token:

    POST /api/eval/token
    {"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}

## Evals and tests
    python -m evals.run     # results in evals/results.md
    pip install pytest && python -m pytest

## Known limits
- SQLite on a free host: accounts and orders can be lost on restart.
- ETA assumes the user is at the centre of their city.
- Order status advances every 30 seconds (simulated).
- Tool calls stream live; reply text arrives whole.
- Chat memory is lost on restart.

## AI use
Built with help from Claude (code, explanations). Run and checked by me.

## Eval results (last complete run, gemini-flash-lite-latest)
40 intents: 35 passed as scored (32 strict), 0 constraint violations, 4.7 tool calls
and 10.7 s on average, 455590 input / 4622 output tokens, free tier.
Later search and scoring changes are not measured. Details: evals/results.md

## Tested in MCP Inspector
add_to_cart, preview_order and place_order worked on the live server;
a fake confirmation id was rejected.

The live demo now uses gemini-3.1-flash-lite (quota). The eval numbers above were measured on gemini-flash-lite-latest, not on this model.
