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
| `backend/app/domain` | Diet and allergy rules, search, cart, group orders, offers, confirmation, order status |
| `backend/app/mcp` | The MCP tools and token check |
| `backend/app/api` | REST routes, chat streaming and live tracking |
| `backend/app/agent` | Genie: the graph (`graph.py`), what it can do (`actions.py`) and how that is done (`hands.py`), the "yes" gate (`gate.py`), the check on what the model says (`claims.py`), the model client |
| `backend/evals` | The 40-intent runner and the model comparison |
| `frontend/src/features` | One folder for each part of the app: home, restaurant, cart, chat, orders, profile |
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
- **"No" withdraws the bill**, in code as well. A later "yes" then has nothing to order.

- **A group order takes the same path.** A bill can be made for the user's cart or for a group they host. The
  fingerprint also covers who chose what, and each dish is checked against the profile of the person who added it.

## Genie is a graph

```mermaid
flowchart LR
  hear -->|new request| decide --> act
  hear -->|"tapped a card, 'the second one'"| act
  hear -->|yes to the bill| order
  hear -->|yes to an offer| accept
  hear -->|"a clear no, 'I'm allergic to nuts'"| finish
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

**Allergies and diets said in the chat are rules, not chat.** `hear` applies them before anything else. The user's own
("I'm allergic to peanuts", "I'm Jain") goes into their profile, so the server checks it on every route, the website
included, and Genie says so. Somebody else's ("my son is allergic") counts for this chat only. Unsafe dishes leave
the cart in the same turn. A chat can make a profile stricter, never looser. Three layers, so that no single one has
to be perfect:

1. Code recognises the common wordings at once, in English, Hinglish and Hindi, without a model.
2. Every action has an `allergies` field. If the model understands a wording that code does not know ("my throat
   closes when groundnuts touch my tongue"), `act` makes it a rule before it carries out anything.
3. "Does this have nuts?" is answered by code from the label. No sentence of a model may say what a dish holds.

**Asking or acting is decided in code** (`must_ask` in `agent/graph.py`). If a message has nothing to search on
("something nice") and nothing is known yet, the model is only allowed to talk, so it asks one question. It never
asks twice in a row. The other way round, with a clear wish ("something spicy", "under 200") talking is not offered, so
it has to show food (`has_a_clear_wish`). In every other case it acts and shows cards or a bill, which is itself the chance to object.

**Words are checked before anyone reads them.** Talking is one of the actions, so a sentence such as "I've added
it" is rejected when nothing was added, and the model has to call the real action.

## Talking to Genie

1. The browser records one message and stops when the person stops talking (`voice/ears.ts`).
2. `POST /api/chat/voice` returns the words. `app/agent/speech.py` picks the model with the router described below.
   Nothing is stored.
3. The words go to `/api/chat`, exactly as if they had been typed.
4. The browser reads the reply aloud, then listens again. An order, an error or silence ends the conversation.

## Choosing a model

Genie is not tied to one model or company. `.env` lists models from best to worst, at any provider with an
OpenAI-compatible API, and `agent/router.py` picks one for every request:

1. **Best first.** The highest-ranked model that is healthy and has room under its limit answers.
2. **Spill over.** If the best model would keep the user waiting over a second, the next one takes the request.
3. **Rest after a failure.** One minute, then two, up to an hour, or as long as the provider asks. A refused key or a
   used-up limit rests every model that shares it. A model that hangs rests alone.
4. **A short queue.** If every model is at its limit, a message waits up to 8 seconds for a turn.
5. **No model at all.** Genie then works from plain code: it finds dishes in English, Hinglish or Hindi, shows cards and
   the bill, and orders after a yes. While everything rests, one message every 5 seconds tries a model again, and the
   others do not wait for it.

The order comes from `python -m evals.rank_models`, which runs real orders on each model alone.
The safety rules are in code, so they hold whichever model answers.

## Untrusted text

Eight restaurant descriptions contain instructions aimed at AI models. The column is named `raw_description`,
and nothing returns it: tools describe a restaurant using its cuisine, city and rating. There is no filter to
get around, because the app never loads the text.

## Other design points

- **Order status is worked out from the time since placing**, with no background job, so a restart cannot leave
  an order stuck. The browser gets changes over server-sent events.
- **MCP is stateless.** Website and MCP tokens have different audiences, so one cannot be used as the other.
- **Cart changes take a lock per user**, so simultaneous taps are handled one after another.
- **Addresses live in one place on each side:** `backend/app/config.py`, and in the website `lib/config.ts`,
  `api/endpoints.ts` and `lib/paths.ts`. All read `.env`.
- **Every request passes the same outer layers** (`api/middleware.py`): security headers, a size limit, the CORS list
  and a plain answer for crashes. Then each route checks the token.

## Handling a crowd

- **Menus are kept in memory** (`domain/menus.py`) and read again every minute. Browsing is most of the traffic, and it
  used to load 3,000 dishes from the database for each search. Adding, previewing and placing still read the database,
  so an old copy can never let an unsafe dish through.
- **Reading never locks.** Only changes to a cart, a group or an order take a lock.
- **15 database connections stay open.** The website uses at most 10 at a time, so MCP clients always have some left.
- **Password checks have their own small queue**, so many sign-ins at once do not hold up people who are ordering.
- **Live tracking works out the next status from the clock** and only looks for a cancellation every 3 seconds.
- `python -m evals.load_test` measures all of this. The README has the numbers.

## If this had to grow

One process handles everything, and it uses one processor core. The request limits, resting models, menus and
the database connection cap are kept inside it. Running several processes would need a shared counter, for
example in Redis. Tables are created at startup, so changing them later would need a migration tool such as
Alembic.
