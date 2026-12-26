class DomainError(Exception):
    """A rule said no. `code` is stable for clients; `message` guides a model."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


# Messages above are written for models ("ask the user..."). People see these instead.
FOR_PEOPLE = {
    "ALLERGEN_CONFLICT": "This contains something you avoid",
    "DIET_CONFLICT": "This does not fit your diet",
    "RESTAURANT_CLOSED": "This restaurant is closed right now",
    "DIFFERENT_RESTAURANT": "Your cart has food from another restaurant",
    "OUT_OF_DELIVERY_AREA": "This restaurant does not deliver to you",
    "OVER_REQUEST_LIMIT": "Over the limit you set, so looking again",
    "UNKNOWN_DISH": "Checking the menu first",
    "CART_EMPTY": "Your cart is empty",
    "CART_CHANGED": "Your cart changed, so here is a new bill",
    "CONFIRMATION_EXPIRED": "That bill expired, so here is a new one",
    "CANNOT_CANCEL": "Too late to cancel: the kitchen has started",
    "OFFER_MINIMUM": "Add a little more food to use this offer",
    "ORDER_NOT_FOUND": "No order found",
    "GROUP_ALREADY_OPEN": "You already have a group order open",
    "GROUP_CLOSED": "This group order is closed",
    "GROUP_NEEDS_RESTAURANT": "Choose a restaurant first",
    "GROUP_NOT_FOUND": "No group order found",
    "TOO_MANY_REQUESTS": "Too many requests. Please wait a little and try again.",
}
