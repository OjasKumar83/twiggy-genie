import { ShoppingBag } from 'lucide-react';
import { plural, rupees } from '../../lib/format';
import styles from './Cart.module.css';
import { useCartActions } from './CartProvider';
import { itemCount, useCart } from './useCart';

/** In the chat on phones: the cart, one tap away, above the message box. */
export function CartBar() {
  const { data } = useCart();
  const { openCart } = useCartActions();
  if (!data?.items.length) return null;
  return (
    <button type="button" className={styles.bar} onClick={openCart} data-cart-target>
      <span>
        {plural(itemCount(data), 'item')} · {rupees(data.total)}
      </span>
      <span className={styles.barAction}>
        <ShoppingBag aria-hidden size={22} /> View cart
      </span>
    </button>
  );
}
