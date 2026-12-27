import { ArrowRight } from 'lucide-react';
import { Link, useMatch } from 'react-router';
import { DishImage } from '../../components/DishImage';
import { RollingNumber } from '../../components/RollingNumber';
import { cx } from '../../lib/cx';
import { plural, rupees } from '../../lib/format';
import { orderPath, PATHS } from '../../lib/paths';
import { useCartActions } from '../cart/CartProvider';
import { itemCount, useCart } from '../cart/useCart';
import { isActive, STATUS, STEPS } from '../orders/status';
import { useOrders } from '../orders/useOrders';
import styles from './LivePill.module.css';

/**
 * What is going on right now, in one place that never moves: food on its way, and what is in the cart.
 * The cart half is for phones; wide screens have it in the top bar.
 */
export function LivePill() {
  // An order's own page has a live stream and shows its progress itself.
  const onOrderPage = useMatch(PATHS.order) !== null;
  // A group's page has its own bar in this place.
  const onGroupPage = useMatch(PATHS.group) !== null;
  const { data: orders } = useOrders(!onOrderPage);
  const { data: cart } = useCart();
  const { openCart } = useCartActions();
  const following = onOrderPage ? undefined : orders?.find(isActive);
  const full = Boolean(cart?.items.length);
  if (onGroupPage || (!following && !full)) return null;

  return (
    <div className={cx(styles.pill, !following && styles.cartOnly)}>
      {following && (
        <Link to={orderPath(following.order_id)} className={styles.order}>
          <Progress step={STEPS.indexOf(following.status)} />
          <span>
            <strong>{STATUS[following.status].short}</strong>
            <small>{following.restaurant_name}</small>
          </span>
        </Link>
      )}
      {full && (
        <button type="button" className={styles.cart} onClick={openCart} data-cart-target>
          <span className={styles.thumbs} aria-hidden>
            {cart!.items.slice(0, following ? 1 : 3).map((line) => (
              <DishImage key={line.dish_id} name={line.name} className={styles.thumb} />
            ))}
          </span>
          <span className={styles.amount}>
            <strong>
              <RollingNumber value={rupees(cart!.total)} />
            </strong>
            <small>{plural(itemCount(cart), 'item')}</small>
          </span>
          <span className={styles.go}>
            {!following && 'View cart'} <ArrowRight aria-label={following ? 'View cart' : undefined} aria-hidden={!following} size={20} />
          </span>
        </button>
      )}
    </div>
  );
}

function Progress({ step }: { step: number }) {
  const { Icon } = STATUS[STEPS[step] ?? 'PLACED'];
  return (
    <span className={styles.progress} aria-hidden>
      <svg viewBox="0 0 44 44">
        <circle cx="22" cy="22" r="20" />
        <circle cx="22" cy="22" r="20" pathLength="100" strokeDasharray={`${12 + step * 22} 100`} />
      </svg>
      <Icon size={20} />
    </span>
  );
}
