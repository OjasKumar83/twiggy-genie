/** Mirrors backend/app/domain/schemas.py and backend/app/api/*.py. */

export type OrderStatus =
  | 'PLACED'
  | 'ACCEPTED'
  | 'PREPARING'
  | 'OUT_FOR_DELIVERY'
  | 'DELIVERED'
  | 'CANCELLED';

export type VegType = 'veg' | 'egg' | 'nonveg';
export type Diet = 'veg' | 'jain' | 'eggetarian' | 'nonveg';

export interface User {
  id: string;
  name: string;
  email: string | null;
  diet: Diet;
  allergens: string[];
  city: string;
  address: string;
  budget: number | null;
}

export interface SignupInput {
  name: string;
  email: string;
  password: string;
  diet: Diet;
  allergens: string[];
  city: string;
  address: string | null;
  budget: number | null;
}

export type ProfileChanges = Partial<
  Pick<User, 'name' | 'diet' | 'allergens' | 'city' | 'address' | 'budget'>
>;

export interface McpToken {
  token: string;
  mcp_url: string;
}

export interface Dish {
  dish_id: string;
  name: string;
  price: number;
  veg_type: VegType;
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  rating: number;
  prep_minutes: number;
  eta_minutes: number;
}

export interface Restaurant {
  restaurant_id: string;
  name: string;
  cuisine: string;
  city: string;
  summary: string;
  rating: number;
  price_band: number;
  open_hours: string;
  is_open: boolean;
}

export interface RestaurantMatch extends Restaurant {
  matching_dishes: Dish[];
  total_matching_dishes: number;
}

export interface SearchResult {
  restaurants: RestaurantMatch[];
  total_restaurants: number;
  note: string | null;
}

export interface MenuResult {
  restaurant: Restaurant;
  dishes: Dish[];
  hidden_unsafe_dishes: number;
  note: string | null;
}

interface CartLine {
  dish_id: string;
  name: string;
  unit_price: number;
  quantity: number;
  line_total: number;
  /** Missing on orders placed before the server recorded it. */
  spice_level?: number | null;
}

export interface Cart {
  restaurant_id: string | null;
  restaurant_name: string | null;
  items: CartLine[];
  /** Food at menu prices. */
  subtotal: number;
  /** What an applied offer takes off. */
  discount: number;
  /** What is paid. */
  total: number;
  currency: 'INR';
}

/** One per restaurant. */
export interface Offer {
  restaurant_id: string;
  title: string;
  min_subtotal: number;
}

export interface CartOffer extends Offer {
  applied: boolean;
  /** 0 while the cart is below the minimum. */
  saving: number;
  add_more: number;
}

export interface SavedDish extends Dish {
  restaurant_id: string;
  restaurant_name: string;
  is_open: boolean;
}

export interface Preview {
  confirmation_id: string;
  expires_at: string;
  cart: Cart;
  delivery_address: string;
  eta_minutes: number;
  warnings: string[];
  next_step: string;
}

export interface Order {
  order_id: string;
  status: OrderStatus;
  restaurant_name: string;
  items: CartLine[];
  discount: number;
  total: number;
  delivery_address: string;
  eta_minutes: number;
  placed_at: string;
  can_cancel: boolean;
}

export interface PlaceOrderResult {
  result: 'order_placed' | 'second_confirmation_required';
  order: Order | null;
  confirmation_id: string | null;
  /** Why a second yes is needed, in words for people. */
  reasons: string[];
  message: string;
}

export interface GroupLine extends CartLine {
  line_id: number;
}

export interface GroupPerson {
  name: string;
  is_you: boolean;
  is_host: boolean;
  items: GroupLine[];
  subtotal: number;
  /** What this person owes the host, after the offer. Shares add up to the total. */
  share: number;
}

/** One order that friends fill together through a link. The host places it. */
export interface Group {
  group_id: string;
  link: string;
  state: 'open' | 'ordered' | 'closed';
  restaurant_id: string;
  restaurant_name: string;
  host_name: string;
  is_host: boolean;
  closes_at: string;
  /** The host first, then in the order they joined. */
  people: GroupPerson[];
  subtotal: number;
  discount: number;
  total: number;
  offer: CartOffer | null;
  /** Only the host gets it, because the order shows a home address. */
  order_id: string | null;
  order_status: OrderStatus | null;
  eta_minutes: number | null;
}
