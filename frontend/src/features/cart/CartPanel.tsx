import { ArrowRight, ShoppingBag } from 'lucide-react';
import { Link, useLocation } from 'react-router';
import { Button, LinkButton } from '../../components/Button';
import { DishImage } from '../../components/DishImage';
import { QuantityStepper } from '../../components/QuantityStepper';
import { Sprig } from '../../components/Sprig';
import { ErrorState, Loading, Notice } from '../../components/States';
import { rupees } from '../../lib/format';
import { SPICE_LABELS } from '../../lib/labels';
import { friendlyError } from '../../lib/messages';
import { PATHS, restaurantPath } from '../../lib/paths';
import { StartGroupButton } from '../groups/StartGroupButton';
import { useCartOffer } from '../offers/useOffers';
import type { Cart } from '../../api/types';
import styles from './Cart.module.css';
import { CheckoutProblem, ReviewBill } from './ReviewBill';
import { Totals } from './Totals';
import { useCart, useSetQuantity } from './useCart';
import { useCheckout } from './useCheckout';

/** The cart, used in the drawer and beside the menu. */
export function CartPanel({ onLeave }: { onLeave?: () => void }) {
  const cart = useCart();
  const quantity = useSetQuantity();
  const checkout = useCheckout(cart.data, { onPlaced: onLeave });
  const withGenie = useLocation().pathname === PATHS.genie;

  if (cart.isPending) return <Loading label="Opening your cart…" />;
  if (cart.isError) return <ErrorState error={cart.error} onRetry={() => void cart.refetch()} />;

  if (!cart.data.items.length) {
    return (
      <div className={styles.empty}>
        <ShoppingBag aria-hidden size={40} />
        <h3>Your cart is empty</h3>
        <p>Add a dish from a menu, or tell Genie what you feel like eating.</p>
        {!withGenie && (
          <LinkButton to={PATHS.genie} onClick={onLeave} icon={<Sprig size={20} />}>
            Ask Genie
          </LinkButton>
        )}
      </div>
    );
  }

  if (checkout.review) return <ReviewBill checkout={checkout} review={checkout.review} onLeave={onLeave} />;

  return (
    <div className={styles.panel}>
      {cart.data.restaurant_id && (
        <p className={styles.from}>
          From{' '}
          <Link to={restaurantPath(cart.data.restaurant_id)} onClick={onLeave}>
            {cart.data.restaurant_name}
          </Link>
        </p>
      )}
      <ul className={styles.lines}>
        {cart.data.items.map((line) => (
          <li key={line.dish_id}>
            <DishImage name={line.name} className={styles.thumb} />
            <div>
              <p className={styles.name}>{line.name}</p>
              <p className={styles.each}>
                {rupees(line.unit_price)} each
                {line.spice_level != null && ` · ${SPICE_LABELS[line.spice_level]}`}
              </p>
            </div>
            <p className={styles.lineTotal}>{rupees(line.line_total)}</p>
            <div className={styles.stepper}>
              <QuantityStepper
                name={line.name}
                quantity={line.quantity}
                disabled={quantity.isPending}
                onChange={(next) => quantity.mutate({ dishId: line.dish_id, quantity: next })}
              />
            </div>
          </li>
        ))}
      </ul>
      {quantity.isError && <Notice tone="error">{friendlyError(quantity.error)}</Notice>}
      <div className={styles.foot}>
        <CartTotals cart={cart.data} />
        <CheckoutProblem checkout={checkout} onLeave={onLeave} />
        <Button wide large onClick={checkout.check} busy={checkout.checking}>
          Check my order <ArrowRight aria-hidden size={22} className={styles.inline} />
        </Button>
        <StartGroupButton wide onStarted={onLeave} />
        <p className={styles.note}>You will see the full bill before anything is ordered.</p>
      </div>
    </div>
  );
}

function CartTotals({ cart }: { cart: Cart }) {
  const { offer, updating, change } = useCartOffer(cart);
  return (
    <Totals
      bill={cart}
      offer={offer}
      updating={updating}
      busy={change.isPending}
      error={change.error}
      onOffer={(apply, done) => change.mutate(apply, { onSuccess: (next) => done(next.total) })}
    />
  );
}
