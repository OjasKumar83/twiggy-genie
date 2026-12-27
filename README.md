# Twiggy Genie

Food ordering you can talk to. Tell Genie "something spicy, veg, under ₹300, no peanuts" and it finds a dish,
fills the cart and shows the bill. Nothing is ordered until you say yes.

**Live:** https://twiggy.13-205-14-246.sslip.io · **MCP server:** `https://twiggy.13-205-14-246.sslip.io/mcp`

| Piece | What it is |
| --- | --- |
| **Twiggy Commerce API** | FastAPI service for accounts, restaurants, carts, orders and live tracking |
| **Twiggy MCP server** | The same rules as MCP tools over Streamable HTTP, with a bearer token for each user |
| **Genie** | A React web app with an agent that orders through that MCP server, showing each step it takes |

[ARCHITECTURE.md](ARCHITECTURE.md) explains how it fits together, and [DECISIONS.md](DECISIONS.md) explains why.

**Talk to it:** open Genie, tap the microphone and speak. It answers aloud and listens again, until the order is
placed. Speak in English, or choose Hindi / Hinglish below the message box.

## Get a test token

No sign-up needed. This creates a new user with the profile you send:

```bash
curl -X POST https://twiggy.13-205-14-246.sslip.io/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}'
```

It returns `{"token": "..."}`. Send it to `/mcp` as `Authorization: Bearer <token>`.

- `diet`: `veg`, `jain`, `eggetarian` or `nonveg`
- `city`: Bengaluru, Chennai, Delhi, Hyderabad, Mumbai or Pune
- `allergens`: any of `dairy`, `gluten`, `soy`, `peanut`, `tree_nut`, `egg`, `shellfish`. Everyday words such as
  "seafood", "paneer" or "maida" work too. If no menu has a label for one, the bill says so.

## Connect an MCP client

**MCP Inspector**, from a terminal:

```bash
npx @modelcontextprotocol/inspector --cli https://twiggy.13-205-14-246.sslip.io/mcp \
  --transport http --header "Authorization: Bearer <token>" --method tools/list
```

**Cursor**, in `mcp.json`:

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "https://twiggy.13-205-14-246.sslip.io/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

**Claude Desktop** starts local programs, so the small [mcp-remote](https://www.npmjs.com/package/mcp-remote) bridge
connects it. In Settings, open Developer, then Edit Config, add this and restart Claude Desktop:

```json
{
  "mcpServers": {
    "twiggy": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://twiggy.13-205-14-246.sslip.io/mcp", "--header", "Authorization:${AUTH}"],
      "env": { "AUTH": "Bearer <token>" }
    }
  }
}
```

Signed-in users can also create and revoke a token on their profile page.

| Tool | What it does |
| --- | --- |
| `search_restaurants` | Finds restaurants and dishes by text, cuisine, price, rating, spice or delivery time |
| `get_menu` | Lists the dishes at one restaurant that are safe for this user |
| `add_to_cart`, `update_cart_item`, `view_cart` | Change or show the cart |
| `preview_order` | Checks everything and returns a `confirmation_id`, valid for 10 minutes |
| `place_order` | Needs that `confirmation_id`. Asks a second time above ₹2,000 |
| `track_order`, `cancel_order` | Follow an order, or cancel it before the kitchen starts |
| `open_group_order`, `preview_group_order` | Get a link for friends to add their own dishes, then the bill for all of it |

## What keeps an order safe

These are code, not prompt instructions:

- **No confirmation, no order.** A `confirmation_id` covers one exact cart, price and address, once.
- **Diet and allergies** are checked when a dish is added, when the bill is made and when the order is placed.
- **Text planted in restaurant data never reaches a model.** No tool returns the original descriptions.
- **Every route needs a signed token (JWT)** except sign-up, sign-in, sign-out, the area list, the health check and
  the eval token. A test goes through every route to prove it.
- **Genie cannot place an order itself.** Our code does, after the user's own clear yes to the bill on screen. A clear
  no withdraws the bill.
- **An allergy mentioned in the chat counts everywhere at once.** It is saved to the profile, and unsafe dishes leave the
  cart in the same moment.

## Eval results

`python -m evals.run_intents` runs all 40 sample intents through the real app and scores them from the raw
dataset, without using a model as the judge. `python -m evals.run_talks` runs 27 longer conversations in which people
say no, mention an allergy late, ask what a dish holds and change their mind. Add `--url` to test a deployed copy.

| 27 Dec 2026, a local copy with the live models: GLM 4.7 Flash first, then Nemotron, Sarvam and Gemini | Result |
| --- | --- |
| Sample orders | **40 of 40** |
| Longer conversations | **27 of 27** |
| Diet, allergy, budget or confirmation violations | **0** |
| Average tool calls per conversation | 3.6 |
| First reply, median and 95th percentile | 1.4 s and 6.7 s |
| Average tokens per conversation | 4,013 in, 80 out |
| Cost per conversation | $0 paid (free tiers), about $0.0002 at list price, without Sarvam's small share |

A conversation runs from the request to the placed order, or to an honest "not possible". Every dish card is
checked too, not only what ends up in the cart. A reply fails if it claims something that did not happen, offers
something else without saying so, or hides why a wish was refused. Full transcripts:
[intents.json](backend/evals/results/intents.json) and [talks.json](backend/evals/results/talks.json). Costs, times and
tokens are from the 40 orders.

**How to read this:**

- The 40 intents use 13 different sentences with different profiles, so this is a small test.
- Three conversations ran at once and queued for our own request limits. The times above leave that queue out. With
  it, the median was 2.0 s.
- The models vary. Two earlier runs that evening passed 39 of 40, with no rule broken. Each miss got a fix in code.
- A free model sometimes hangs. After 8 seconds without an answer, the next model takes over.
- **Each model alone:** on the 13 different sentences, GLM 4.7 Flash, Nemotron Super and Qwen 4 passed 13, and Sarvam
  105B and Gemini 3.5 Flash-Lite 12. The weakest passed 8. **None broke a diet, allergy, budget or confirmation
  rule**, because those are in code. [ranking.json](backend/evals/results/ranking.json) has every model.
- **Four failures and what changed.**
  1. The first full run passed 39. In Pune, which has no paneer biryani, Genie showed the closest paneer
     dishes. The user then said "yes, get 10 of the closest paneer dish you have", and it showed the same
     cards again. Now, once the closest dishes are on screen, asking for one adds it and shows the bill.
  2. After the speed work, a run passed 39 again. Hyderabad has no Chinese restaurants. The model that writes
     the reply was busy, so Genie used a fixed sentence, which said only "that exact dish isn't available".
     Now the fixed sentence names the food and the allergy too.

  3. The 40 sample orders all passed while a real conversation still went wrong. In 20 messages on the demo site,
     Genie doubled a dish, missed "ha bhai karde order" and invented spice levels. The sample orders are short, so
     they never showed it. Now code checks each sentence against the facts, and that conversation is a set of tests.

  4. An independent audit scored 77 of 100 while our evals passed. Genie got seven of ten refusals wrong, and an allergy
     told in the chat did not protect the website's cart. Our scoring was too kind: nobody in it ever said no. We made it
     stricter, added the longer conversations, and moved the rules from the prompt into code. Then new wordings such as
     "my throat closes when groundnuts touch my tongue" still got through our word lists. So now the model reports an
     allergy in a field of its own, and code enforces it before any food is chosen.

  A test covers each one.

## Under load

`python -m evals.load_test` sends in a crowd: half use the website and half are MCP clients. Everyone signs up, searches,
fills a cart and orders, pausing about a second between steps. The server had one process on two logical
processors, with Postgres.

| | Before tuning, 100 people | Now, 100 people | Now, 200 people |
| --- | --- | --- | --- |
| Home page, median | 2.4 s, one request | 0.09 s, all six requests | 0.7 s, all six requests |
| MCP search, median | 0.4 s | 0.02 s | 0.13 s |
| Placing an order, median | 0.03 to 0.06 s | 0.03 s | 0.2 s on MCP, 0.9 s on the website |
| Failed requests | 0 | 0 | 0 |

The home page is now measured the way the website opens it, with six requests at once. Before tuning, only the
restaurant list was measured. The most memory used fell from 817 MB to 213 MB. Everyone signs up within the
first two seconds, which is harsher than real life: passwords are slow to check on purpose, so at 200 people a
sign-in took 7 seconds while everyone else carried on.

**With no AI at all,** Genie still finds dishes, shows the bill and orders, in English, Hinglish and Hindi. 40 people
chatting while every AI provider hung got a typical answer in 0.4 seconds, and nothing failed. The first few waited up to
23 seconds, until Genie noticed.

These numbers are from a laptop, limited to two logical processors. The small server will be slower.

## Run it locally

You need Python 3.11 or newer and Node 24.

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt      # Windows: .venv\Scripts\pip
cp .env.example .env
```

In `.env`, set `JWT_SECRET` (the file shows how to make one) and at least one model key: `LLM__NVIDIA__KEY` from
[build.nvidia.com](https://build.nvidia.com) or `LLM__GEMINI__KEY` from
[Google AI Studio](https://aistudio.google.com/apikey). Everything except the Genie chat works without one.
Model names, limits, paths and allowed websites are in the same file, each with a comment.
To try every model once, run `python -m app.agent.check_models`.

Genie works with any OpenAI-compatible provider. It uses the best model that is free and moves on when one is busy
or down: see [Choosing a model](ARCHITECTURE.md#choosing-a-model).

```bash
.venv/bin/uvicorn app.main:app                     # Windows: .venv\Scripts\uvicorn
```

In a second terminal, start the website, then open http://localhost:5173:

```bash
cd frontend
cp .env.example .env
npm ci
npm run dev
```

**Tests:** `python -m pytest` in `backend`, and `npm test` in `frontend`.
**Putting it on a server:** [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Use another frontend

The website and the backend only know each other's address:

- `CORS_ORIGINS` in `backend/.env` lists the websites that may call the API.
- `VITE_BASE_URL` in `frontend/.env` is the backend's address.

A new frontend needs only the first one. It signs in with `POST /api/auth/login`, which sets an HttpOnly cookie, or with
`POST /api/auth/token`, which returns a bearer token. Every route is listed at `/docs`.

## Known limits

- Over MCP we can prove that a bill was previewed, but not that a person said yes. In Genie we can do both.
- The dataset has no label for some allergens, such as fish. We check dish names and warn the user.
- Offers are our own addition to the dataset. They are applied only when the user taps one.
- Voice understands English best. In Hindi and Hinglish it can mishear a word, so Genie shows what it heard, and
  nothing is ordered without a yes to the bill. Our free plan hears about 100 Hindi recordings a day with the best
  model, then uses weaker ones.
- Hindi replies are read aloud only if the browser has a Hindi voice. Without one, they stay on screen.
- Restaurants, payments and deliveries are simulated. An order takes four minutes to arrive.
