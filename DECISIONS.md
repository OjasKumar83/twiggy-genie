# Decisions

Why Twiggy Genie works the way it does. Newest decisions go at the bottom of each section.

## Safety
- **The confirmation id lives in code.** A prompt can be talked out of a rule; a database row cannot. Each id
  authorises one exact cart, price and address, for one user, once, for 10 minutes. Any change voids it.
- **Orders above ₹2,000 ask twice.** The first `place_order` places nothing and returns a new id. Going over
  the user's usual budget is a warning on the bill, not a second question. The contract still needs only a confirmation id.
- **Injected text is removed by construction, not detection.** Eight restaurant descriptions contain prompt
  injections. No tool returns a description: summaries are built from cuisine, city and rating. No tool
  accepts a delivery address either.
- **Placing an order voids every older bill.** An audit found that an unused id from before an order could
  order the same food again.
- **Wrong passwords are limited** to 8 per account from one address in 15 minutes.
- **Sign-in uses a JWT in an HttpOnly cookie**, so a script on the page cannot read it. Cookies are sent by
  themselves, so changes are accepted only from websites in `CORS_ORIGINS`. Other apps can use a bearer token.
- **Signing out ends the token itself.** Before, a copied token worked until it expired. We store the ids of
  ended tokens, which costs one database lookup for each request.
- **Unsafe settings stop the server from starting:** a short or example `JWT_SECRET`, or `*` as an allowed website.
- **Sign-ups, test tokens, chat messages and request size are limited**, so one visitor cannot use up the model
  limit or fill the database.
- **Rules run at add, preview and place.** The profile or a restaurant's status can change in between.
- **Allergens the dataset does not label (for example fish)** are matched against dish names, with a warning
  that this cannot be guaranteed.
- **Known limit:** over MCP we cannot prove that a human said yes, only that a preview happened. Genie can,
  because our own code sees the user's messages.

## Commerce
- **One domain layer** is shared by the REST API and the MCP server, so neither can skip a rule.
- **No delivery fee or tax**, so "under ₹300" means exactly that.
- **Only `is_open` decides whether a restaurant takes orders**, as the dataset README says. Hours are shown.
- **ETA** = slowest dish's prep time + straight-line distance x 1.3 at 25 km/h, measured from the area named in
  the address. We match areas ourselves, so a home address is never sent to a map service.
- **Order status is calculated from the time since placing**, not advanced by a background worker, so a
  restart cannot leave an order stuck.
- **Another city's dish can be added to a cart but not previewed**, since it cannot be delivered.
- **Offers are our own addition and are never applied by themselves.** The user taps, and code works out the
  saving. MCP totals stay at menu prices until then, so budget rules mean the same for every client.
- **The ₹2,000 rule uses the price before the offer**, so a discount cannot hide a big order. Applying or
  removing an offer voids the confirmation id, like any other change of price.

- **A group order is one order with one host.** Friends add dishes through a link, and each dish is checked against
  the diet and allergies of the person who added it. Only the host can see the bill, confirm and pay, with the same
  confirmation id as any other order. A dish added after the bill voids it.
- **The group page never shows why a dish stopped suiting somebody**, only whose it is. An allergy is private. The
  host's address and order id stay with the host for the same reason.
- **Splitting an offer:** we round the running total, not each share, so the shares add up to the exact bill.
- **We do not split the payment itself.** The page shows what each person owes the host.

## MCP
- **Stateless Streamable HTTP with JSON responses**, so any instance can serve any request.
- **Separate token audiences** for the website and MCP: one cannot be used as the other.
- **One extra tool, `update_cart_item`**, because "make it two" and swaps need an exact quantity.
- **Group tools are shown to Genie's model only when the user talks about a group.** In a live test it opened a group order
  for "get me a chicken biryani". Words in the prompt are a hint; a tool it cannot see is a rule.
- **Two more tools for group orders.** Genie is a normal MCP client, so it needs them too. Their descriptions say when
  not to use them, so a model ordering for four people itself still uses the cart. `place_order` did not change.

## Search
- **Search understands descriptions, not only names.** In our first model comparison, both models searched for
  "spicy veg", which is in no dish name, and found nothing. One needed six searches and the other gave up.
  Words such as spicy, veg, jain, "under 300" and "no peanuts" now become filters. The same request takes one search.
- **When nothing matches exactly, search returns the closest dishes and says so**, so the agent can be honest.
- **The text "None" is read as "not given"**, because some models write it for filters they do not need.
- **The usual budget is not a hard limit.** Going over it shows a warning. Only a limit stated in the chat blocks.

## Genie
- **The model has no `place_order` tool.** When a bill is on screen and the user's very next message is a clear
  yes, `agent/gate.py` decides and our code places the order. "Yes, but make it three" is a change, not a yes.
- **Yes is matched against a short list of words, not judged by a model**, so it is predictable and testable.
  "do" counts only inside phrases such as "kar do", because in Hindi it also means two.
- **A clear no is matched in code too.** An audit refused ten bills, and Genie got seven wrong: the model asked again,
  and the next "yes" ordered. Now "no", "cancel that" or "rehne do" withdraws the bill without a model.
- **An allergy said in the chat is saved to the profile.** It used to live only in the chat, so a dish that was already
  in the cart could still be ordered from the website. We save only the user's own allergy, and we say so.
- **The model reports an allergy in a field, and code acts on it.** We first grew a list of wordings, and each new
  conversation found one that was missing. On eight wordings our lists did not know, the field caught six, with no
  false alarm on four other messages. It missed two about milk and paneer, so the lists and the labels stay too.
- **Every number in a reply must be in the facts**, not only prices. A model once made up a delivery time in Hindi.
- **Bills in Hindi use fixed sentences.** A small free model said that an order was placed before it was.
- **The model does not get the user's name.** It does not need it, and once mixed it into a sentence.
- **A dish the user turns down makes room for the next one.** After "not this one", the first dish used to stay in the
  cart and the bill was for two. Now the next choice replaces it, unless they say "too" or "also".
- **One card per dish when the dishes cannot come together.** In this dataset every dish belongs to one kind of
  restaurant, so "biryani, dosa and gulab jamun" can never be one order. Genie shows one of each and says why.
- **Too expensive is not the same as unavailable.** Genie now names the cheapest total and asks to raise the limit.
- **Every outcome has a fixed sentence in three languages.** "I could not do that" used to appear after things that had
  worked, whenever the model was slow.
- **Genie is a real MCP client** of our own `/mcp`, so it gets no shortcut around the rules.
- **LangGraph, with one typed state.** The first version was a loop in which the model called every tool itself.
  It forgot context, took 5 to 36 seconds and sometimes skipped a step. Now it makes one choice, code does the
  steps, and the model words the result. Typical replies take 2 to 3 seconds.
- **Checks the model cannot skip:** every cart change ends with a bill, a limit such as "under 300" and allergies
  mentioned only in the chat apply to every search, a dish that clashes with a newly mentioned allergy is taken
  out, and another restaurant's cart is never emptied without asking.
- **The model must always pick an action, and talking is one of them.** In a live test it said "I've added a spicy
  dish" and had added nothing. Now code reads its words first and rejects claims like that.
- **Suggestions follow a small table of food sense**, so "dinner" does not bring a dessert first. It only changes
  the order, and never hides a dish somebody asked for.
- **Placed orders and tracking use fixed sentences**, not the model: instant, and never wrong.
- **False claims are corrected.** In testing the model once said "Order confirmed!" when nothing was placed.
  The code now adds "nothing is ordered yet".
- **A ranked list of models, not one model.** Free tiers fail and have limits. Twelve people messaging at once
  waited 24 seconds for a typical finished reply on one model, and 13 with the router, while two Gemini calls failed.
- **Several companies, because limits belong to accounts.** More NVIDIA models make Genie sturdier, not bigger: we
  assume they share one limit. Real extra room comes from another provider.
- **The rank comes from real orders, then from reading chats.** Of 15 NVIDIA models we tried, 4 answered. Nemotron
  Super and Qwen 4 passed 13 of 13 test orders. Nemotron Nano Omni passed 12, but answered Hinglish in English and
  asked "which card will you use to pay?", so it ranks below Gemini. No model broke a safety rule.
- **GLM on Cloudflare goes first.** It passed 13 of 13 and has the largest free daily allowance of those that did.
  Sarvam passed 12, but typically answers in 0.4 seconds, so it goes above Qwen, whose slowest replies took 27.
- **Weak wording is fixed for every model, not by swapping models.** GLM passed every order, yet in chats it answered
  Hindi in English and said food was "on the way" before the order. Code now catches both.
- **Why a dish was left out is said by code.** Weaker models offered other dishes without saying that the wish
  clashed with an allergy. Our first version of that sentence crashed when only a cuisine was named. The 40 orders
  caught it: 36 passed, then 40.
- **The reply language is worked out in code:** Hindi, Hinglish or English. In testing, a Hindi request got an
  English reply. A short "2" or a tapped quick reply does not change the language.
- **Hidden reasoning is off for the main model.** It took about 7 seconds for each step, against 1.3 without, and
  chose the same actions in our test. Earlier, without it, the model swapped a level 2 dish for a level 3 one and
  called it milder. Code now does that comparison. The smallest model, Lightning, still needs reasoning to choose well.
- **Settings errors never print values.** A missing setting once printed part of a key to the terminal.

- **The model's sentence is checked before anybody sees it.** In a real talk on our demo site, Genie said that a
  second Pani Puri "bumps the spice level to 5" and offered extra chilli that no restaurant can add. Now code
  compares each sentence after an action with the facts: spice, prices, what is in the cart, and whether anything
  was ordered. If it is wrong, a fixed sentence takes its place. The reply appears at once instead of word by word.
- **Naming a dish sets it, "one more" adds it.** Saying "order" once doubled a dish that was already in the cart.
- **"Hotter" is a comparison, so code makes it.** Search only knew "spicy", which is level 4 or more. Genie then
  claimed that nothing was hotter, while Delhi had level 5 dishes. "Hotter", "the spiciest" and "level 5" now have
  exact meanings, in English, Hinglish and Hindi.
- **A bill always ends with a question about the order.** A yes places it, so "do you like it?" must not be the
  last question.

## Voice

- **We record, and our server turns it into text.** The first version used the browser's own speech service. Brave
  has the button but not the service, so every try failed. Recording works in every modern browser.
- **Free Whisper models: Groq first, then Cloudflare.** Both got our test sentence right, in 0.6 and 1.6 seconds.
  On a computer, Chrome's own service runs alongside. It shows the words live, and it is the backup.
- **Hindi has its own model and hint.** The first version gave Whisper an English hint and used the smaller
  "turbo" model. "Mera order kahan hai?" came back as "Where is my order?", so Genie answered in English. We
  compared the free options on eight computer-spoken Hindi and Hinglish sentences. The full Whisper model with a Hinglish hint was
  best, in about half a second. We correct the few words it often misspells, such as "peanut" and "cart".
- **An allergy counts in any wording.** Testing Hindi showed that our code missed "mungfali se allergy hai", and even
  "I have a peanut allergy" in English. Only an allergy in the profile was safe. 29 of 42 test sentences failed. Now
  all 42 pass, and Genie and the MCP search share the fix.
- **Silence can never say yes.** Given three seconds of silence, both models answered "Altyazı M.K." and were sure
  of it. So the browser sends a recording only after it hears a voice, and the server drops invented text.
- **A spoken yes is a typed yes.** It goes through the same check, on the bill that is on screen.
- **Genie speaks with the browser's own voice.** It is free. Without a Hindi voice on the device, Hindi replies stay
  on screen, because an English voice cannot read them.

## Running it
- **One process for each copy.** The model limits are counted in memory, so two processes would double it.
- **We measured before optimising.** `evals/load_test.py` showed that 100 people signing in and browsing waited 2.4
  seconds for the home page and used 817 MB, on a server with 2 GB. The causes were reading every dish from the
  database for each search, opening new database connections in a rush, and password hashing at 64 MB each.
- **Menus may be one minute old in search, never at checkout.** That is the trade we accept for speed.
- **Passwords use OWASP's recommended Argon2id cost** (19 MB, 2 passes), not the library's default of 64 MB on 4 threads.
- **The number of threads made no difference** when we tried 8, 16 and 40, so we left the default.
- **Genie must work without AI.** Free limits run out, and a load test must not need a paid key. We tested it with no
  keys, and with providers that accept a request and never answer. The second test found waits of 50 seconds. One message now
  spends at most 15 seconds on failing models, and skips a model that failed for somebody else while it queued.
- **Genie does not check our own MCP answers a second time.** That check downloaded every tool's schema for each
  message and took more than a quarter of the processor time.
- **NVIDIA's limit is set to 30 requests a minute, not 40.** Our limiter lets a conversation burst by 5, so a setting of 35
  could reach exactly 40 in the first minute, NVIDIA's reported limit.
- **Our website, API and MCP share one address on the server**, so the login cookie needs no cross-site exceptions.
  The code does not depend on it: in development they run at two addresses.
