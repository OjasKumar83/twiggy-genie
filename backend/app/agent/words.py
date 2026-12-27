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
        "that": "that exact dish",
        "minding": "I picked them with your {allergy} allergy in mind.",
        "took_out": "I took out {dishes}, because you avoid {avoid}.",
        "already": "{dishes} is already in your cart.",
        "bill": "Here is your bill: {dishes}, ₹{total}, in about {minutes} minutes. Shall I place the order?",
        "second_yes": "₹{total} is a big order, so please say yes once more.",
        "raise": "That brings the total to ₹{total}. Shall I raise your limit?",
        "new_cart": "{dishes} comes from {place}, but your cart is from {old}, and one order comes from one "
        "restaurant. Shall I empty the cart and start a new one?",
        "cards": "Here is what I found. Which one would you like?",
        "sorry": "I could not do that. Could you say it another way?",
        "simple": "I can only do simple things right now. Tell me a dish, such as masala dosa under 200, and "
        "I will find it. Your cart is safe.",
    },
    HINGLISH: {
        "closest": "Aapke paas {dish} nahi mila, yeh sabse milti-julti dishes hain.",
        "that": "exactly wahi dish",
        "minding": "Inhe aapki {allergy} allergy ka dhyan rakhkar chuna hai.",
        "took_out": "Maine {dishes} hata diya, kyunki aap {avoid} nahi lete.",
        "already": "{dishes} pehle se aapke cart mein hai.",
        "bill": "Yeh raha aapka bill: {dishes}, ₹{total}, lagbhag {minutes} minute mein. Order kar doon?",
        "second_yes": "₹{total} ka bada order hai, isliye ek baar aur haan bol dijiye.",
        "raise": "Isse total ₹{total} ho jayega. Limit badha doon?",
        "new_cart": "{dishes} {place} se hai, par aapka cart {old} ka hai. "
        "Ek order ek hi restaurant se hota hai. Purana cart khali karke naya shuru karoon?",
        "cards": "Yeh options mile. Kaun sa chahiye?",
        "sorry": "Yeh nahi ho paya. Ek baar alag tarah se bataiye?",
        "simple": "Abhi sirf simple kaam ho sakte hain. Dish ka naam batao, jaise masala dosa under 200. "
        "Aapka cart safe hai.",
    },
    HINDI: {
        "closest": "आपके पास {dish} नहीं मिला, ये सबसे मिलती-जुलती डिश हैं।",
        "that": "ठीक वही खाना",
        "minding": "इन्हें आपकी {allergy} एलर्जी का ध्यान रखकर चुना है।",
        "took_out": "मैंने {dishes} हटा दिया, क्योंकि आप {avoid} नहीं लेते।",
        "already": "{dishes} पहले से आपके कार्ट में है।",
        "bill": "यह रहा आपका बिल: {dishes}, ₹{total}, लगभग {minutes} मिनट में। ऑर्डर कर दूँ?",
        "second_yes": "₹{total} का बड़ा ऑर्डर है, इसलिए एक बार और हाँ कहिए।",
        "raise": "इससे कुल ₹{total} हो जाएगा। लिमिट बढ़ा दूँ?",
        "new_cart": "{dishes} {place} से है, पर आपका कार्ट {old} का है। एक ऑर्डर एक ही रेस्टोरेंट से होता है। "
        "पुराना कार्ट खाली करके नया शुरू करूँ?",
        "cards": "ये विकल्प मिले। कौन सा चाहिए?",
        "sorry": "यह नहीं हो पाया। एक बार दूसरे तरीके से बताइए?",
        "simple": "अभी सिर्फ़ आसान काम हो सकते हैं। डिश का नाम बताइए, जैसे masala dosa under 200। "
        "आपका कार्ट सुरक्षित है।",
    },
}


ASK = {ENGLISH: "Shall I place the order?", HINGLISH: "Order kar doon?", HINDI: "ऑर्डर कर दूँ?"}


def spice(dish: dict, asked: int, language: str) -> str:
    name, level = dish["name"], dish["spice_level"]
    same = level == asked
    if language == HINDI:
        return f"{'हाँ' if same else 'नहीं'}, {name} का तीखापन 5 में से {level} है।"
    if language == HINGLISH:
        return f"{'Haan' if same else 'Nahi'}, {name} ka spice level {level} hai, 5 mein se."
    return f"{'Yes' if same else 'No'}, {name} is spice level {level} out of 5."


def sorry(language: str) -> str:
    return _PLAIN[language]["sorry"]


def simple_only(language: str) -> str:
    return _PLAIN[language]["simple"]


def plain(state: State, avoid: list[str]) -> str:
    """The same facts a model would put into nicer words. `avoid` holds every allergy we know of."""
    say, parts = _PLAIN[state["reply_in"]], []
    for done in state["outcome"]:
        if done["did"] == "took_out":
            parts.append(
                say["took_out"].format(dishes=", ".join(done["dishes"]), avoid=", ".join(state["avoid"]))
            )
        elif done["did"] == "already_in_the_cart":
            parts.append(say["already"].format(dishes=", ".join(done["dishes"])))
        elif done.get("honest_note"):
            parts.append(say["closest"].format(dish=done.get("asked_for") or say["that"]))
            if avoid:
                parts.append(say["minding"].format(allergy=", ".join(avoid).replace("_", " ")))
    if state["bill"]:
        preview = state["bill"]["preview"]
        dishes = ", ".join(f"{i['quantity']} x {i['name']}" for i in preview["cart"]["items"])
        ask = say["second_yes" if preview["second_ask"] else "bill"]
        parts += preview["warnings"] if state["reply_in"] == ENGLISH else []
        parts.append(
            ask.format(total=preview["cart"]["total"], dishes=dishes, minutes=preview["eta_minutes"])
        )
    elif state["offer"] and "new_limit" in state["offer"]:
        parts.append(say["raise"].format(total=state["offer"]["new_limit"]))
    elif state["offer"]:
        dishes = ", ".join(line["name"] for line in state["offer"]["lines"])
        place, old = state["offer"]["restaurant"], state["cart"]["restaurant_name"]
        parts.append(say["new_cart"].format(dishes=dishes, place=place, old=old))
    elif state["options"]:
        parts.append(say["cards"])
    return " ".join(parts) or say["sorry"]
