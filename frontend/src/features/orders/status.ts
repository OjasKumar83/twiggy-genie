import { Bike, ChefHat, CircleCheck, CircleX, PackageCheck, ReceiptText, type LucideIcon } from 'lucide-react';
import type { Order, OrderStatus } from '../../api/types';

/** Still on its way: neither delivered nor cancelled. */
export const isActive = ({ status }: Pick<Order, 'status'>) => status !== 'DELIVERED' && status !== 'CANCELLED';

export const STEPS: OrderStatus[] = ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED'];

export const STATUS: Record<OrderStatus, { short: string; headline: string; next: string; Icon: LucideIcon }> = {
  PLACED: { short: 'Order placed', headline: 'Your order is placed', next: 'Waiting for the restaurant to accept it.', Icon: ReceiptText },
  ACCEPTED: { short: 'Accepted', headline: 'The restaurant said yes', next: 'They will start cooking shortly.', Icon: CircleCheck },
  PREPARING: { short: 'Cooking', headline: 'Your food is being cooked', next: 'A rider picks it up when it is ready.', Icon: ChefHat },
  OUT_FOR_DELIVERY: { short: 'On the way', headline: 'Your food is on the way', next: 'Keep your phone close.', Icon: Bike },
  DELIVERED: { short: 'Delivered', headline: 'Delivered. Enjoy your food!', next: 'Nothing more to do.', Icon: PackageCheck },
  CANCELLED: { short: 'Cancelled', headline: 'This order was cancelled', next: 'Nothing will be delivered.', Icon: CircleX },
};
