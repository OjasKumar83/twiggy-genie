import { ArrowLeft, ArrowRight, ShieldAlert, ShoppingBag, Sparkle } from 'lucide-react';
import { Link } from 'react-router';
import { Bill } from '../../components/Bill';
import { Button, LinkButton } from '../../components/Button';
import { QuantityStepper } from '../../components/QuantityStepper';
import { ErrorState, Loading, Notice } from '../../components/States';
import { rupees } from '../../lib/format';
import { friendlyError } from '../../lib/messages';
import styles from './Cart.module.css';
import { useCart, useSetQuantity } from './useCart';
import { useCheckout } from './useCheckout';

/** The cart, used in the drawer and beside the menu. */
export function CartPanel({ onLeave = () => undefined }: { onLeave?: () => void }) {
  const cart = useCart();
  const quantity = useSetQuantity();
  const checkout = useCheckout(cart.data, onLeave);
  const { review } = checkout;

  if (cart.isPending) return <Loading label="Opening your cart…" />;
  if (cart.isError) return <ErrorState error={cart.error} onRetry={() => void cart.refetch()} />;

  if (!cart.data.items.length) {
    return (
      <div className={styles.empty}>
        <ShoppingBag aria-hidden size={40} />
        <h3>Your cart is empty</h3>
        <p>Add a dish from a menu, or tell Genie what you feel like eating.</p>
        <LinkButton to="/genie" onClick={onLeave} icon={<Sparkle aria-hidden size={20} />}>
          Ask Genie
        </LinkButton>
      </div>
    );
  }

  const problem = checkout.error && (
    <Notice tone="error">
      {checkout.unsure ? (
        <p>
          We lost the connection while ordering, so it may or may not have gone through.{' '}
          <Link to="/orders" onClick={onLeave}>
            Look in Orders
          </Link>{' '}
          before you try again.
        </p>
      ) : (
        friendlyError(checkout.error)
      )}
    </Notice>
  );

  if (review) {
    const { preview, secondAsk } = review;
    return (
      <Bill
        cart={preview.cart}
        address={preview.delivery_address}
        etaMinutes={preview.eta_minutes}
        warnings={secondAsk ? [] : preview.warnings}
      >
        <div className={styles.actions}>
          {secondAsk && (
            <Notice tone="warn" icon={<ShieldAlert aria-hidden size={28} />}>
              <p role="alert">
                <strong>Please check once more. Nothing is ordered yet.</strong>
              </p>
              <p>{secondAsk}</p>
            </Notice>
          )}
          {problem}
          {checkout.unsure ? (
            <LinkButton to="/orders" wide large onClick={onLeave}>
              Look in Orders
            </LinkButton>
          ) : checkout.error ? (
            <Button wide large onClick={checkout.check} busy={checkout.checking}>
              Check my order again
            </Button>
          ) : (
            <Button
              wide
              large
              onClick={checkout.confirm}
              busy={checkout.placing}
              disabled={Boolean(secondAsk) && !checkout.armed}
            >
              {secondAsk ? `Yes, order for ${rupees(preview.cart.total)}` : 'Yes, place my order'}
            </Button>
          )}
          <Button
            wide
            variant="secondary"
            onClick={checkout.back}
            disabled={checkout.placing}
            icon={<ArrowLeft aria-hidden size={20} />}
          >
            {secondAsk ? 'No, go back' : 'Change my cart'}
          </Button>
        </div>
        {!secondAsk && (
          <p className={styles.note}>
            Wrong address?{' '}
            <Link to="/profile" onClick={onLeave}>
              Change it in your profile
            </Link>
          </p>
        )}
      </Bill>
    );
  }

  return (
    <div className={styles.panel}>
      <p>
        From{' '}
        <Link to={`/restaurants/${cart.data.restaurant_id}`} onClick={onLeave}>
          {cart.data.restaurant_name}
        </Link>
      </p>
      <ul className={styles.lines}>
        {cart.data.items.map((line) => (
          <li key={line.dish_id}>
            <div>
              <p className={styles.name}>{line.name}</p>
              <p className={styles.each}>{rupees(line.unit_price)} each</p>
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
        <p className={styles.total}>
          <span>Total</span>
          <span>{rupees(cart.data.total)}</span>
        </p>
        {problem}
        <Button wide large onClick={checkout.check} busy={checkout.checking}>
          Check my order <ArrowRight aria-hidden size={22} className={styles.inline} />
        </Button>
        <p className={styles.note}>You will see the full bill before anything is ordered.</p>
      </div>
    </div>
  );
}
