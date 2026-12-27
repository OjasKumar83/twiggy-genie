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
  groups: '/groups',
  group: (groupId: string) => `/groups/${id(groupId)}`,
  groupDish: (groupId: string, dishId: string) => `/groups/${id(groupId)}/dishes/${id(dishId)}`,
  groupLine: (groupId: string, lineId: number) => `/groups/${id(groupId)}/lines/${lineId}`,
  groupOffer: (groupId: string) => `/groups/${id(groupId)}/offer`,
  groupPreview: (groupId: string) => `/groups/${id(groupId)}/preview`,
  chat: '/chat',
  voice: (language: 'en' | 'hi') => `/chat/voice?language=${language}`,
} as const;
