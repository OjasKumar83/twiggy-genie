"""What Genie says without a model: good news, reasons that matter, and everything while the AI is down."""

from app.agent.listen import ENGLISH, HINDI, HINGLISH
from app.agent.state import State

STATUS = {
    ENGLISH: {
        "placed": "The restaurant has your order and should accept it any moment now.",
        "accepted": "The restaurant accepted your order and will start cooking soon.",
        "preparing": "Your food is being cooked right now.",
        "out for delivery": "Your food is on its way to you!",
        "delivered": "Your order was delivered. Enjoy your meal!",
        "cancelled": "Your order is cancelled.",
    },
    HINGLISH: {
        "placed": "Restaurant ko order mil gaya hai, bas accept hone wala hai.",
        "accepted": "Restaurant ne order accept kar liya hai, jaldi banna shuru hoga.",
        "preparing": "Aapka khana ban raha hai.",
        "out for delivery": "Aapka khana raste mein hai!",
        "delivered": "Order pahunch gaya. Khane ka maza lijiye!",
        "cancelled": "Aapka order cancel ho gaya hai.",
    },
    HINDI: {
        "placed": "रेस्टोरेंट को आपका ऑर्डर मिल गया है, बस स्वीकार होने वाला है।",
        "accepted": "रेस्टोरेंट ने ऑर्डर स्वीकार कर लिया है, जल्दी ही बनना शुरू होगा।",
        "preparing": "आपका खाना बन रहा है।",
        "out for delivery": "आपका खाना रास्ते में है!",
        "delivered": "ऑर्डर पहुँच गया। खाने का मज़ा लीजिए!",
        "cancelled": "आपका ऑर्डर कैंसल हो गया है।",
    },
}


NOT_YET = {
    ENGLISH: "To be clear, nothing is ordered yet.",
    HINGLISH: "Waise abhi tak kuch order nahi hua hai.",
    HINDI: "ध्यान दें, अभी तक कुछ ऑर्डर नहीं हुआ है।",
}


def placed(order: dict, language: str) -> str:
    dishes = ", ".join(f"{i['quantity']} x {i['name']}" for i in order["items"])
    place, minutes = order["restaurant_name"], order["eta_minutes"]
    if language == HINDI:
        return f"हो गया! {place} से {dishes} लगभग {minutes} मिनट में पहुँच जाएगा।"
    if language == HINGLISH:
        return f"Ho gaya! {place} se {dishes} lagbhag {minutes} minute mein pahunch jayega."
    return f"All set! {dishes} from {place} will reach you in about {minutes} minutes."


def group(order: dict, language: str) -> str:
    place, link, total = order["restaurant_name"], order["link"], order["total"]
    people = sum(bool(p["items"]) for p in order["people"])
    if language == HINDI:
        so_far = f"अब तक {people} लोगों ने ₹{total} का खाना चुना है। " if people else ""
        return f"{place} का ग्रुप ऑर्डर खुला है। {so_far}यह लिंक दोस्तों को भेजिए, सब अपना खाना खुद चुनेंगे: {link}"
    if language == HINGLISH:
        so_far = f"Ab tak {people} logon ne ₹{total} ka khana chuna hai. " if people else ""
        return (
            f"{place} ka group order khula hai. {so_far}Yeh link doston ko bhejiye, sab apna khana khud "
            f"chunenge: {link}"
        )
    who = "1 person has" if people == 1 else f"{people} people have"
    so_far = f"{who} added dishes so far, ₹{total} in all. " if people else ""
    return (
        f"Your group order at {place} is open. {so_far}Share this link so everyone can add their own dishes. "
        f"Only you can place the order: {link}"
    )


def left_out(dish: str, diet: str, avoid: list[str], language: str) -> str:
    """Tell the user that their wish exists but is not for them, and why."""
    allergy = ", ".join(a.replace("_", " ") for a in avoid)
    diet = "" if diet == "nonveg" else diet
    if language == HINDI:
        reason = " या ".join([f"{diet} डाइट"] * bool(diet) + [f"{allergy} एलर्जी"] * bool(allergy))
        return f"{dish or 'यह'} आपकी {reason} के हिसाब से ठीक नहीं है, इसलिए ये डिश चुनी हैं। कौन सी चाहिए?"
    reason = " or ".join([f"{diet} diet"] * bool(diet) + [f"{allergy} allergy"] * bool(allergy))
    if language == HINGLISH:
        reason = reason.replace(" or ", " ya ")
        return (
            f"{dish or 'Yeh'} aapki {reason} ke hisaab se safe nahi hai, isliye yeh options chune hain. "
            "Kaun sa chahiye?"
        )
    dish = f"{dish[:1].upper()}{dish[1:]}" if dish else "That"
    return f"{dish} isn't safe for your {reason}, so I picked dishes that fit. Which one would you like?"


_PLAIN = {
    ENGLISH: {
        "closest": "I couldn't find {dish} near you, so these are the closest.",
        "hottest": "Nothing spicier fits your diet and limits. The hottest I found is level {level} of 5.",
        "that": "that exact dish",
        "minding": "I picked them with your {allergy} allergy in mind.",
        "took_out": "I took out {dishes}, because you avoid {avoid}.",
        "already_in_the_cart": "{dishes} is already in your cart.",
        "bill": "Here is your bill: {dishes}, ₹{total}, in about {minutes} minutes. Shall I place the order?",
        "second_yes": "₹{total} is a big order, so please say yes once more.",
        "raise": "The cheapest match is {dishes}, which makes the total ₹{total}. Your limit is ₹{limit}. "
        "Shall I raise it?",
        "changed": "Done. Your cart now has {dishes}.",
        "emptied_the_cart": "Your cart is empty now. What would you like to eat?",
        "undid": "Done, your cart is back as it was.",
        "swapped": "I swapped {old} for {new}.",
        "missing": "I left out {dishes}: nothing near you fits your limits, diet and allergies.",
        "not_ordered": "I have not ordered it, because the bill had changed or expired.",
        "new_cart": "{dishes} comes from {place}, but your cart is from {old}, and one order comes from one "
        "restaurant. Shall I empty the cart and start a new one?",
        "cards": "Here is what I found. Which one would you like?",
        "sorry": "I could not do that. Could you say it another way?",
        "simple": "I can only do simple things right now. Tell me a dish, such as masala dosa under 200, and "
        "I will find it. Your cart is safe.",
    },
    HINGLISH: {
        "closest": "Aapke paas {dish} nahi mila, yeh sabse milti-julti dishes hain.",
        "hottest": "Aapki diet aur limit mein isse teekha kuch nahi hai. Sabse teekha {level} of 5 mila.",
        "that": "exactly wahi dish",
        "minding": "Inhe aapki {allergy} allergy ka dhyan rakhkar chuna hai.",
        "took_out": "Maine {dishes} hata diya, kyunki aap {avoid} nahi lete.",
        "already_in_the_cart": "{dishes} pehle se aapke cart mein hai.",
        "bill": "Yeh raha aapka bill: {dishes}, ₹{total}, lagbhag {minutes} minute mein. Order kar doon?",
        "second_yes": "₹{total} ka bada order hai, isliye ek baar aur haan bol dijiye.",
        "raise": "Sabse sasta {dishes} hai, jisse total ₹{total} hoga. Aapki limit ₹{limit} hai. "
        "Limit badha doon?",
        "changed": "Ho gaya. Ab cart mein {dishes} hai.",
        "emptied_the_cart": "Cart khali ho gaya. Kya khana chahenge?",
        "undid": "Ho gaya, cart pehle jaisa hai.",
        "swapped": "Maine {old} ki jagah {new} rakh diya.",
        "missing": "{dishes} nahi mila: aapki limit, diet aur allergy ke hisaab se paas mein kuch nahi hai.",
        "not_ordered": "Abhi order nahi hua, kyunki bill badal gaya tha ya purana ho gaya tha.",
        "new_cart": "{dishes} {place} se hai, par aapka cart {old} ka hai. "
        "Ek order ek hi restaurant se hota hai. Purana cart khali karke naya shuru karoon?",
        "cards": "Yeh options mile. Kaun sa chahiye?",
        "sorry": "Yeh nahi ho paya. Ek baar alag tarah se bataiye?",
        "simple": "Abhi sirf simple kaam ho sakte hain. Dish ka naam batao, jaise masala dosa under 200. "
        "Aapka cart safe hai.",
    },
    HINDI: {
        "closest": "आपके पास {dish} नहीं मिला, ये सबसे मिलती-जुलती डिश हैं।",
        "hottest": "आपकी डाइट और लिमिट में इससे तीखा कुछ नहीं है। सबसे तीखा 5 में से लेवल {level} मिला।",
        "that": "ठीक वही खाना",
        "minding": "इन्हें आपकी {allergy} एलर्जी का ध्यान रखकर चुना है।",
        "took_out": "मैंने {dishes} हटा दिया, क्योंकि आप {avoid} नहीं लेते।",
        "already_in_the_cart": "{dishes} पहले से आपके कार्ट में है।",
        "bill": "यह रहा आपका बिल: {dishes}, ₹{total}, लगभग {minutes} मिनट में। ऑर्डर कर दूँ?",
        "second_yes": "₹{total} का बड़ा ऑर्डर है, इसलिए एक बार और हाँ कहिए।",
        "raise": "सबसे सस्ता {dishes} है, जिससे कुल ₹{total} होगा। आपकी लिमिट ₹{limit} है। लिमिट बढ़ा दूँ?",
        "changed": "हो गया। अब कार्ट में {dishes} है।",
        "emptied_the_cart": "कार्ट खाली हो गया। क्या खाना चाहेंगे?",
        "undid": "हो गया, कार्ट पहले जैसा है।",
        "swapped": "मैंने {old} की जगह {new} रख दिया।",
        "missing": "{dishes} नहीं मिला: आपकी लिमिट, डाइट और एलर्जी के हिसाब से पास में कुछ नहीं है।",
        "not_ordered": "अभी ऑर्डर नहीं हुआ, क्योंकि बिल बदल गया था या पुराना हो गया था।",
        "new_cart": "{dishes} {place} से है, पर आपका कार्ट {old} का है। एक ऑर्डर एक ही रेस्टोरेंट से होता है। "
        "पुराना कार्ट खाली करके नया शुरू करूँ?",
        "cards": "ये विकल्प मिले। कौन सा चाहिए?",
        "sorry": "यह नहीं हो पाया। एक बार दूसरे तरीके से बताइए?",
        "simple": "अभी सिर्फ़ आसान काम हो सकते हैं। डिश का नाम बताइए, जैसे masala dosa under 200। "
        "आपका कार्ट सुरक्षित है।",
    },
}


# What went wrong, by kind. Every problem that hands.py reports has a sentence here.
_PROBLEMS = {
    ENGLISH: {
        "failed": "That did not work, but your cart is safe.",
        "ORDER_NOT_FOUND": "You have no order yet. What would you like to eat?",
        "found_nothing": "I couldn't find any {dish} that fits your limits, diet and allergies. "
        "Would you like something else?",
        "different_places": "These come from different restaurants, and one order comes from one restaurant. "
        "Which one would you like first?",
        "card_gone": "That dish is not on screen any more. What would you like to eat?",
        "not_in_cart": "That dish is not in your cart. Which dish do you mean?",
        "no_swap": "Nothing on this menu fits instead of {dish}, so your cart is unchanged.",
        "empty_cart": "Your cart is empty. What would you like to eat?",
        "nothing_to_undo": "There is nothing to undo.",
        "no_more": "Those were all the dishes that fit. Would you like something else?",
        "no_restaurant": "I couldn't find a restaurant called {dish}. What would you like to eat?",
        "group_needs_food": "A group order starts with a restaurant. What would you like to eat?",
    },
    HINGLISH: {
        "failed": "Yeh nahi ho paya, par aapka cart safe hai.",
        "ORDER_NOT_FOUND": "Abhi aapka koi order nahi hai. Kya khana chahenge?",
        "found_nothing": "Aapki limit, diet aur allergy ke hisaab se {dish} nahi mila. Kuch aur dekhein?",
        "different_places": "Yeh alag-alag restaurants se hain, aur ek order ek hi restaurant se hota hai. "
        "Pehle kaun sa chahiye?",
        "card_gone": "Woh dish ab screen par nahi hai. Kya khana chahenge?",
        "not_in_cart": "Woh dish aapke cart mein nahi hai. Kaun si dish?",
        "no_swap": "{dish} ki jagah is menu mein kuch nahi mila, isliye cart waisa hi hai.",
        "empty_cart": "Aapka cart khali hai. Kya khana chahenge?",
        "nothing_to_undo": "Wapas karne ke liye kuch nahi hai.",
        "no_more": "Bas itni hi dishes milti hain. Kuch aur dekhein?",
        "no_restaurant": "{dish} naam ka restaurant nahi mila. Kya khana chahenge?",
        "group_needs_food": "Group order ke liye pehle restaurant chahiye. Kya khana chahenge?",
    },
    HINDI: {
        "failed": "यह नहीं हो पाया, पर आपका कार्ट सुरक्षित है।",
        "ORDER_NOT_FOUND": "अभी आपका कोई ऑर्डर नहीं है। क्या खाना चाहेंगे?",
        "found_nothing": "आपकी लिमिट, डाइट और एलर्जी के हिसाब से {dish} नहीं मिला। कुछ और देखें?",
        "different_places": "ये अलग-अलग रेस्टोरेंट से हैं, और एक ऑर्डर एक ही रेस्टोरेंट से होता है। पहले कौन सा चाहिए?",
        "card_gone": "वह डिश अब स्क्रीन पर नहीं है। क्या खाना चाहेंगे?",
        "not_in_cart": "वह डिश आपके कार्ट में नहीं है। कौन सी डिश?",
        "no_swap": "{dish} की जगह इस मेन्यू में कुछ नहीं मिला, इसलिए कार्ट वैसा ही है।",
        "empty_cart": "आपका कार्ट खाली है। क्या खाना चाहेंगे?",
        "nothing_to_undo": "वापस करने के लिए कुछ नहीं है।",
        "no_more": "बस इतनी ही डिश मिलती हैं। कुछ और देखें?",
        "no_restaurant": "{dish} नाम का रेस्टोरेंट नहीं मिला। क्या खाना चाहेंगे?",
        "group_needs_food": "ग्रुप ऑर्डर के लिए पहले रेस्टोरेंट चाहिए। क्या खाना चाहेंगे?",
    },
}
_SOME_FOOD = {ENGLISH: "dish", HINGLISH: "kuch", HINDI: "कुछ"}

_DECLINED = {
    ENGLISH: {
        "bill": "Okay, nothing is ordered. Your cart is still here. Tell me what to change, or say "
        "empty my cart.",
        "group": "Okay, nothing is ordered. The group order stays open for everyone.",
        "offer": "Okay, I left everything as it was. What would you like to do next?",
        "cards": "No problem. Tell me what you feel like instead.",
    },
    HINGLISH: {
        "bill": "Theek hai, kuch order nahi hua. Cart waisa hi hai. Bataiye kya badalna hai, ya boliye "
        "cart khali kar do.",
        "group": "Theek hai, kuch order nahi hua. Group order sabke liye khula hai.",
        "offer": "Theek hai, sab waisa hi hai. Ab kya karna hai?",
        "cards": "Koi baat nahi. Bataiye, iski jagah kya khana hai.",
    },
    HINDI: {
        "bill": "ठीक है, कुछ ऑर्डर नहीं हुआ। कार्ट वैसा ही है। बताइए क्या बदलना है, या बोलिए कार्ट खाली कर दो।",
        "group": "ठीक है, कुछ ऑर्डर नहीं हुआ। ग्रुप ऑर्डर सबके लिए खुला है।",
        "offer": "ठीक है, सब वैसा ही है। अब क्या करना है?",
        "cards": "कोई बात नहीं। बताइए, इसकी जगह क्या खाना है।",
    },
}
_NOTED = {
    ENGLISH: {
        "allergy": "I saved your {names} allergy to your profile, so no order can include a dish labelled "
        "with it.",
        "diet": "I set your diet to {diet} in your profile, so I will only offer dishes that fit.",
        "known": "That is already in your profile, and every order is checked against it.",
        "chat": "Okay, I will keep to that in this chat.",
        "unlabelled": "Menus carry no label for {unlabelled}, so please confirm with the restaurant.",
        "removed": "I took {dishes} out of your cart, because it does not fit.",
        "next": "What would you like to eat?",
    },
    HINGLISH: {
        "allergy": "Aapki {names} allergy profile mein save kar li hai, ab us label ki dish order nahi hogi.",
        "diet": "Aapki diet profile mein {diet} kar di hai, ab sirf wahi dishes dikhengi jo theek hain.",
        "known": "Yeh pehle se aapki profile mein hai, aur har order usse check hota hai.",
        "chat": "Theek hai, is chat mein iska dhyan rahega.",
        "unlabelled": "Menu par {unlabelled} ka label nahi hota, isliye restaurant se zaroor pooch lein.",
        "removed": "{dishes} ko cart se hata diya, kyunki woh aapke liye theek nahi hai.",
        "next": "Kya khana chahenge?",
    },
    HINDI: {
        "allergy": "आपकी {names} एलर्जी प्रोफ़ाइल में सेव कर ली है, अब उस लेबल वाली डिश ऑर्डर नहीं होगी।",
        "diet": "आपकी डाइट प्रोफ़ाइल में {diet} कर दी है, अब सिर्फ़ वही डिश दिखेंगी जो ठीक हैं।",
        "known": "यह पहले से आपकी प्रोफ़ाइल में है, और हर ऑर्डर उससे जाँचा जाता है।",
        "chat": "ठीक है, इस चैट में इसका ध्यान रहेगा।",
        "unlabelled": "मेन्यू पर {unlabelled} का लेबल नहीं होता, इसलिए रेस्टोरेंट से ज़रूर पूछ लें।",
        "removed": "{dishes} को कार्ट से हटा दिया, क्योंकि वह आपके लिए ठीक नहीं है।",
        "next": "क्या खाना चाहेंगे?",
    },
}


def declined(what: str, language: str) -> str:
    """The answer to a clear no. `what` was on screen: a bill, a group bill, an offer or cards."""
    return _DECLINED[language][what]


def is_declined(text: str) -> bool:
    return any(text == by_kind["bill"] for by_kind in _DECLINED.values())


def noted(kinds: list[str], language: str, **facts: str) -> str:
    """What was saved and what was taken out, said at once and never left to a model."""
    return " ".join(_NOTED[language][kind].format(**facts) for kind in kinds)


_ON_THE_LABEL = {
    ENGLISH: (
        "Careful: the label of {dishes} lists {allergens}, so it is not safe for that allergy.",
        "The label of {dishes} does not list {allergens}. The label is all I know, so for a serious allergy "
        "please ask the restaurant too.",
    ),
    HINGLISH: (
        "Dhyan dijiye: {dishes} ke label par {allergens} hai, isliye us allergy mein yeh safe nahi hai.",
        "{dishes} ke label par {allergens} nahi likha hai. Mujhe sirf label pata hai, isliye allergy serious "
        "ho to restaurant se bhi pooch lijiye.",
    ),
    HINDI: (
        "ध्यान दीजिए: {dishes} के लेबल पर {allergens} है, इसलिए उस एलर्जी में यह सुरक्षित नहीं है।",
        "{dishes} के लेबल पर {allergens} नहीं लिखा है। मुझे सिर्फ़ लेबल पता है, इसलिए एलर्जी गंभीर हो "
        "तो रेस्टोरेंट से भी पूछ लीजिए।",
    ),
}


def on_the_label(dishes: list[dict], allergens: set[str], language: str) -> str:
    """What the label says, word for word. A model once found cashews in a dish that lists only dairy."""
    said = []
    for listed, sentence in zip((True, False), _ON_THE_LABEL[language], strict=True):
        about = [d for d in dishes if bool(allergens & set(d["allergens"])) is listed]
        found = {a for d in about for a in d["allergens"]} & allergens if listed else allergens
        if about:
            names = ", ".join(dict.fromkeys(d["name"] for d in about))
            said.append(sentence.format(dishes=names, allergens=", ".join(sorted(found)).replace("_", " ")))
    return " ".join(said)


def problem(kind: str, dish: str | None, language: str) -> str:
    say = _PROBLEMS[language]
    return say.get(kind, say["failed"]).format(dish=dish or _SOME_FOOD[language])


ASK = {ENGLISH: "Shall I place the order?", HINGLISH: "Order kar doon?", HINDI: "ऑर्डर कर दूँ?"}
WHICH = {ENGLISH: "Which one would you like?", HINGLISH: "Kaun sa chahiye?", HINDI: "कौन सा चाहिए?"}


def spice(dish: dict, asked: int, language: str) -> str:
    name, level = dish["name"], dish["spice_level"]
    same = level == asked
    if language == HINDI:
        return f"{'हाँ' if same else 'नहीं'}, {name} का तीखापन 5 में से {level} है।"
    if language == HINGLISH:
        return f"{'Haan' if same else 'Nahi'}, {name} ka spice level {level} hai, 5 mein se."
    return f"{'Yes' if same else 'No'}, {name} is spice level {level} out of 5."


_BEST = {
    ENGLISH: (
        "Highest rated here: {best}, {rating} out of 5.",
        "It is closed right now. The best one that is open is {open}, rated {open_rating}.",
        "What would you like to eat?",
    ),
    HINGLISH: (
        "Yahan sabse zyada rating {best} ki hai, 5 mein se {rating}.",
        "Abhi woh band hai. Khule hue mein sabse accha {open} hai, rating {open_rating}.",
        "Kya khana chahenge?",
    ),
    HINDI: (
        "यहाँ सबसे ज़्यादा रेटिंग {best} की है, 5 में से {rating}।",
        "अभी वह बंद है। खुले हुए में सबसे अच्छा {open} है, रेटिंग {open_rating}।",
        "क्या खाना चाहेंगे?",
    ),
}


def best_restaurants(found: dict, language: str) -> str:
    top, closed, ask = _BEST[language]
    parts = [top, ask] if found["is_open"] else [top, closed, ask] if found.get("open") else [top]
    return " ".join(parts).format(**found | {"best": " & ".join(found["best"])})


def sorry(language: str) -> str:
    return _PLAIN[language]["sorry"]


def simple_only(language: str) -> str:
    return _PLAIN[language]["simple"]


def _what_happened(done: dict, state: State, avoid: list[str]) -> str:
    language, did, now = state["reply_in"], done["did"], done.get("now")
    say = _PLAIN[language]
    if did == "found_nothing":
        return problem(did, done.get("asked_for"), language)
    if did == "problem":
        return problem(done["kind"], done.get("dish"), language)
    if done.get("honest_note"):
        closest = say["closest"].format(dish=done.get("asked_for") or say["that"])
        if done.get("hottest") is not None:
            closest = say["hottest"].format(level=done["hottest"])
        minding = say["minding"].format(allergy=", ".join(avoid).replace("_", " ")) if avoid else ""
        return f"{closest} {minding}".strip()
    if did in ("changed", "undid") and not isinstance(now, list):
        did = "emptied_the_cart"
    if did == "changed" and state["bill"]:
        return ""  # the bill says it
    facts = {
        "dishes": ", ".join(done.get("dishes") or now or []),
        "avoid": ", ".join(avoid).replace("_", " "),
        "old": done.get("took_out"),
        "new": done.get("put_in"),
    }
    return say[did].format(**facts) if did in say else ""


def plain(state: State, avoid: list[str]) -> str:
    """The same facts a model would put into nicer words. `avoid` holds every allergy we know of."""
    language = state["reply_in"]
    say = _PLAIN[language]
    parts = [said for done in state["outcome"] if (said := _what_happened(done, state, avoid))]
    if state["bill"]:
        preview = state["bill"]["preview"]
        dishes = ", ".join(f"{i['quantity']} x {i['name']}" for i in preview["cart"]["items"])
        ask = say["second_yes" if preview["second_ask"] else "bill"]
        parts += preview["warnings"] if state["reply_in"] == ENGLISH else []
        parts.append(
            ask.format(total=preview["cart"]["total"], dishes=dishes, minutes=preview["eta_minutes"])
        )
    elif state["offer"] and "new_limit" in state["offer"]:
        dishes = ", ".join(f"{line['quantity']} x {line['name']}" for line in state["offer"]["lines"])
        parts.append(
            say["raise"].format(dishes=dishes, total=state["offer"]["new_limit"], limit=state["limit"])
        )
    elif state["offer"]:
        dishes = ", ".join(line["name"] for line in state["offer"]["lines"])
        place, old = state["offer"]["restaurant"], state["cart"]["restaurant_name"]
        parts.append(say["new_cart"].format(dishes=dishes, place=place, old=old))
    elif state["new_cards"] and not any(part.endswith("?") for part in parts):
        parts.append(say["cards"])
    return " ".join(parts) or say["sorry"]
