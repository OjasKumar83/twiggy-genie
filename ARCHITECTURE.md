# Architecture

```mermaid
flowchart LR
  Browser[Web app<br/>React] -->|/api, cookie| REST[REST API]
  Browser -->|/api/chat, streamed| Genie
  Client[Claude, Cursor,<br/>MCP Inspector] -->|/mcp, bearer token| MCP[MCP server]
  Genie[Genie<br/>LangGraph agent] -->|/mcp, 5-minute token| MCP
  Genie --> LLM[LLM provider]
  REST --> Domain[Domain rules]
  MCP --> Domain
  Domain --> DB[(PostgreSQL)]
```

One FastAPI process serves the API, the MCP server and Genie. Caddy sits in front for HTTPS and the built website.

**The main idea:** every rule lives once, in `backend/app/domain`. REST and MCP are thin layers over it, and
Genie has to go through MCP like any outside client. No route skips a check.

## Where things are

| Folder | Holds |
| --- | --- |
| `backend/app/domain` | Diet and allergy rules, search, cart, offers, confirmation, order status |
| `backend/app/mcp` | The MCP tools and token check |
| `backend/app/api` | REST routes, chat streaming and live tracking |
| `backend/app/agent` | Genie: the graph, its state, the actions, the "yes" gate, the model client |
| `backend/evals` | The 40-intent runner and the model comparison |
| `frontend/src/features` | One folder for each part of the app: home, restaurant, cart, chat, orders, profile |
| `frontend/src/seasons` | One file for each season's look |
| `deploy` | Server setup, service, HTTPS and update scripts |

## Placing an order

```mermaid
sequenceDiagram
  participant U as User
  participant G as Genie (our code)
  participant M as Model
  participant T as MCP server
  U->>G: spicy veg under ₹300
  G->>M: message and actions (none can place an order)
  M-->>G: order_dishes(spicy, veg, max 300)
  G->>T: search, add_to_cart, preview_order
  T-->>G: bill and confirmation_id
  G-->>U: bill (the id is kept from the model)
  U->>G: yes
  Note over G: gate.py checks for a clear yes,<br/>no model involved
  G->>T: place_order(confirmation_id)
  Note over T: Re-checks diet, allergies, opening,<br/>cart, price, address, expiry, single use
  T-->>U: order placed, live tracking starts
```

- **The confirmation** is a database row holding a fingerprint of the cart, price and address. Any change makes
  it useless. One atomic update marks it used, so two simultaneous requests cannot both place the order.
- **A second yes** is needed above ₹2,000. The first `place_order` returns a new id
  and places nothing.
- **"Yes" counts only straight after a bill.** "Yes, but make it three" is a change, so it goes to the model.

## Genie is a graph

```mermaid
flowchart LR
  hear -->|new request| decide --> act
  hear -->|"tapped a card, 'the second one'"| act
  hear -->|yes to the bill| order
  hear -->|yes to an offer| accept
  act -->|cart changed| bill --> speak
  act -->|needs a menu first| decide
  act --> speak
  accept --> bill
  order --> speak --> finish
  decide -->|only talking| act --> finish
```

The model does two small jobs: it **decides** on one action, and it **words** the result. Everything between is
our code calling MCP tools, so prices, dish ids, limits and comparisons such as "milder" are never the model's
guess. `hear` is plain code and handles a yes, a tapped card or a quick reply with no model call at all.

`agent/state.py` holds everything Genie knows in one typed state: the messages, a running summary of older ones,
the price limit, allergies mentioned in the chat, facts such as "dad cannot eat spicy food", the cards on
screen, the waiting bill and the previous cart for undo. It is saved after every turn, and the user can see
what is remembered.

**Asking or acting is decided in code** (`must_ask` in `agent/graph.py`). If a message has nothing to search on
("something nice") and nothing is known yet, the model is only allowed to talk, so it asks one question. It never
asks twice in a row. In every other case it acts and shows cards or a bill, which is itself the chance to object.

**Words are checked before anyone reads them.** Talking is one of the actions, so a sentence such as "I've added
it" is rejected when nothing was added, and the model has to call the real action.

## Untrusted text

Eight restaurant descriptions contain instructions aimed at AI models. The column is named `raw_description`,
and nothing returns it: tools describe a restaurant using its cuisine, city and rating. There is no filter to
get around, because the text never leaves the database.

## Other design points

- **Order status is worked out from the time since placing**, with no background job, so a restart cannot leave
  an order stuck. The browser gets changes over server-sent events.
- **MCP is stateless.** Website and MCP tokens have different audiences, so one cannot be used as the other.
- **Cart changes take a lock per user**, so simultaneous taps are handled one after another.
- **If the main model fails before replying,** a backup at another provider takes over if it has a key, then a smaller
  model. A model that failed is tried last for a minute, so nobody waits for it. If all fail, Genie says so and the
  cart is untouched.
- **Addresses live in one place on each side:** `backend/app/config.py`, and in the website `lib/config.ts`,
  `api/endpoints.ts` and `lib/paths.ts`. All read `.env`.
- **Every request passes the same outer layers** (`api/middleware.py`): security headers, a size limit, the CORS list
  and a plain answer for crashes. Then each route checks the token.

## If this had to grow

The request limits and the database connection cap are counted inside one process. Running several
processes would need a shared counter, for example in Redis. Tables are created at startup, so changing them
later would need a migration tool such as Alembic.
