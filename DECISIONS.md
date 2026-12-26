# Decisions

Why Twiggy Genie works the way it does. Newest decisions go at the bottom of each section.

## Safety
- **The confirmation id lives in code.** A prompt can be talked out of a rule; a database row cannot. Each id
  authorises one exact cart, price and address, for one user, once, for 10 minutes. Any change voids it.
- **Orders above ₹2,000 or above the user's budget ask twice.** The first `place_order` places nothing and
  returns a new id. The contract still needs only a confirmation id.
- **Injected text is removed by construction, not detection.** Eight restaurant descriptions contain prompt
  injections. No tool returns a description: summaries are built from cuisine, city and rating. No tool
  accepts a delivery address either.
- **Rules run at add, preview and place.** The profile or a restaurant's status can change in between.
- **Allergens the dataset does not label (for example fish)** are matched against dish names, with a warning
  that this cannot be guaranteed.
- **Known limit:** over MCP we cannot prove that a human said yes, only that a preview happened. Genie can,
  because our own code sees the user's messages.

## Commerce
- **One domain layer** is shared by the REST API and the MCP server, so neither can skip a rule.
- **No delivery fee or tax**, so "under ₹300" means exactly that.
- **Only `is_open` decides whether a restaurant takes orders**, as the dataset README says. Hours are shown.
- **ETA** = slowest dish's prep time + straight-line distance x 1.3 at 25 km/h.
- **Order status is calculated from the time since placing**, not advanced by a background worker, so a
  restart cannot leave an order stuck.
- **Another city's dish can be added to a cart but not previewed**, since it cannot be delivered.

## MCP
- **Stateless Streamable HTTP with JSON responses**, so any instance can serve any request.
- **Separate token audiences** for the website and MCP: one cannot be used as the other.
- **One extra tool, `update_cart_item`**, because "make it two" and swaps need an exact quantity.

## Search
- **Search understands descriptions, not only names.** In our first model comparison, both models searched for
  "spicy veg", which is in no dish name, and found nothing. One needed six searches and the other gave up.
  Words such as spicy, veg, jain, "under 300" and "no peanuts" now become filters. The same request takes one search.
- **When nothing matches exactly, search returns the closest dishes and says so**, so the agent can be honest.
- **The text "None" is read as "not given"**, because some models write it for filters they do not need.
- **The usual budget is not a hard limit.** Going over it asks twice. Only a limit stated in the chat blocks.
