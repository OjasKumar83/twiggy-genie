import { ShoppingBag } from 'lucide-react';
import { plural, rupees } from '../../lib/format';
import styles from './Cart.module.css';
import { useCartActions } from './CartProvider';
import { itemCount, useCart } from './useCart';

/** Phones: a bar that stays in reach whenever the cart has something in it. */
export function CartBar() {
  const { data } = useCart();
  const { openCart } = useCartActions();
  if (!data?.items.length) return null;
  return (
    <button type="button" className={styles.bar} onClick={openCart}>
      <span>
        {plural(itemCount(data), 'item')} · {rupees(data.total)}
      </span>
      <span className={styles.barAction}>
        <ShoppingBag aria-hidden size={22} /> View cart
      </span>
    </button>
  );
}
