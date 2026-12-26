# Architecture

```mermaid
flowchart LR
  Browser[Web app<br/>React] -->|/api, cookie| REST[REST API]
  Browser -->|/api/chat, streamed| Genie
  Client[Claude, Cursor,<br/>MCP Inspector] -->|/mcp, bearer token| MCP[MCP server]
  Genie[Genie<br/>agent loop] -->|/mcp, 5-minute token| MCP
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
| `backend/app/agent` | Genie: prompt, model client, tool checks, the "yes" gate, memory |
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
  G->>M: message and tools (no place_order)
  M->>T: search, add_to_cart, preview_order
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
- **A second yes** is needed above ₹2,000 or the user's budget. The first `place_order` returns a new id
  and places nothing.
- **"Yes" counts only straight after a bill.** "Yes, but make it three" is a change, so it goes to the model.

## How Genie decides to ask or act

- **Act** when there is anything to search on: a dish, cuisine, price or diet. It picks the best fit and shows
  the bill, which is itself the chance to object.
- **Ask one question** when there is nothing to go on ("something nice"), or when the request points at
  something that does not exist ("make it two" with an empty cart).

`agent/tools.py` checks what the model asks for. It can add only dishes a tool has shown it, a price limit
the user stated is always applied, allergies mentioned only in chat are enforced, and a cart from another
restaurant is not emptied before the user has been asked.

## Untrusted text

Eight restaurant descriptions contain instructions aimed at AI models. The column is named `raw_description`,
and nothing returns it: tools describe a restaurant using its cuisine, city and rating. There is no filter to
get around, because the text never leaves the database.

## Other design points

- **Order status is worked out from the time since placing**, with no background job, so a restart cannot leave
  an order stuck. The browser gets changes over server-sent events.
- **MCP is stateless.** Website and MCP tokens have different audiences, so one cannot be used as the other.
- **Cart changes take a lock per user**, so simultaneous taps are handled one after another.
- **If the main model fails before replying,** a second model takes over. If both fail, Genie says so and the
  cart is untouched.

## If this had to grow

The LLM request limit and the database connection cap are counted inside one process. Running several
processes would need a shared counter, for example in Redis. Tables are created at startup, so changing them
later would need a migration tool such as Alembic.
