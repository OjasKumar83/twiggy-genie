/** Every backend route this website calls. They are added to the API address from .env. */

const id = encodeURIComponent;

export const ENDPOINTS = {
  signup: '/auth/signup',
  login: '/auth/login',
  logout: '/auth/logout',
  me: '/auth/me',
  mcpToken: '/auth/mcp-token',
  revokeTokens: '/auth/revoke-tokens',
  restaurants: '/restaurants',
  menu: (restaurantId: string) => `/restaurants/${id(restaurantId)}/menu`,
  offers: '/offers',
  cart: '/cart',
  cartItems: '/cart/items',
  cartItem: (dishId: string) => `/cart/items/${id(dishId)}`,
  cartOffer: '/cart/offer',
  cartPreview: '/cart/preview',
  orders: '/orders',
  order: (orderId: string) => `/orders/${id(orderId)}`,
  cancelOrder: (orderId: string) => `/orders/${id(orderId)}/cancel`,
  orderEvents: (orderId: string) => `/orders/${id(orderId)}/events`,
  saved: '/saved',
  savedDish: (dishId: string) => `/saved/${id(dishId)}`,
  chat: '/chat',
} as const;
