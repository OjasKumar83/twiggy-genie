import { ArrowLeft, ArrowRight, ShieldAlert, ShoppingBag } from 'lucide-react';
import { useState } from 'react';
import { Link, useLocation } from 'react-router';
import { Bill } from '../../components/Bill';
import { Button, LinkButton } from '../../components/Button';
import { DishImage } from '../../components/DishImage';
import { QuantityStepper } from '../../components/QuantityStepper';
import { RollingNumber } from '../../components/RollingNumber';
import { Sprig } from '../../components/Sprig';
import { ErrorState, Loading, Notice } from '../../components/States';
import { ApiError } from '../../api/http';
import { rupees } from '../../lib/format';
import { SPICE_LABELS } from '../../lib/labels';
import { friendlyError } from '../../lib/messages';
import { PATHS, restaurantPath } from '../../lib/paths';
import { CartOfferBox } from '../offers/CartOfferBox';
import { useCartOffer } from '../offers/useOffers';
import type { Cart } from '../../api/types';
import styles from './Cart.module.css';
import { useCart, useSetQuantity } from './useCart';
import { useCheckout } from './useCheckout';

const CART_CONFLICTS = new Set(['ALLERGEN_CONFLICT', 'DIET_CONFLICT']);

/** The cart, used in the drawer and beside the menu. */
export function CartPanel({ onLeave }: { onLeave?: () => void }) {
  const cart = useCart();
  const quantity = useSetQuantity();
  const checkout = useCheckout(cart.data, onLeave);
  const { review } = checkout;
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

  const problem = checkout.error && (
    <Notice tone="error">
      {checkout.unsure ? (
        <p>
          We lost the connection while ordering, so it may or may not have gone through.{' '}
          <Link to={PATHS.orders} onClick={onLeave}>
            Look in Orders
          </Link>{' '}
          before you try again.
        </p>
      ) : checkout.error instanceof ApiError && CART_CONFLICTS.has(checkout.error.code) ? (
        // The server's wording is about adding a dish; here the dish is already in the cart.
        'Something in your cart doesn’t fit your diet or allergies. Remove it, then check again.'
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
        {checkout.renewed && !secondAsk && (
          <Notice tone="warn">
            <p role="alert">{checkout.renewed}</p>
          </Notice>
        )}
        {!secondAsk && (
          <p className={styles.note}>
            Wrong address?{' '}
            <Link to={PATHS.profile} onClick={onLeave}>
              Change it in your profile
            </Link>
          </p>
        )}
        <div className={styles.actions}>
          {secondAsk && (
            <Notice tone="warn" icon={<ShieldAlert aria-hidden size={28} />}>
              <p role="alert">
                <strong>Please check once more. Nothing is ordered yet.</strong>
              </p>
              {secondAsk.map((reason) => (
                <p key={reason}>{reason}</p>
              ))}
            </Notice>
          )}
          {problem}
          {checkout.unsure ? (
            <LinkButton to={PATHS.orders} wide large onClick={onLeave}>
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
              disabled={!checkout.armed}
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
      </Bill>
    );
  }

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
        <Totals cart={cart.data} />
        {problem}
        <Button wide large onClick={checkout.check} busy={checkout.checking}>
          Check my order <ArrowRight aria-hidden size={22} className={styles.inline} />
        </Button>
        <p className={styles.note}>You will see the full bill before anything is ordered.</p>
      </div>
    </div>
  );
}

/** The offer, then what there is to pay. */
function Totals({ cart }: { cart: Cart }) {
  const { offer, updating, change } = useCartOffer(cart);
  /** The total after pressing "Save", while that press is being celebrated. */
  const [applied, setApplied] = useState<number | null>(null);
  const celebrate = applied === cart.total; // over once the cart moves on
  const off = cart.discount > 0;

  return (
    <>
      {offer && (
        <CartOfferBox
          offer={offer}
          celebrate={celebrate}
          busy={change.isPending}
          disabled={updating}
          onChange={(apply) => {
            setApplied(null);
            change.mutate(apply, {
              onSuccess: (next) => apply && setApplied(next.total),
            });
          }}
        />
      )}
      {change.isError && <Notice tone="error">{friendlyError(change.error)}</Notice>}
      {off && (
        <dl className={styles.sums}>
          <div>
            <dt>Food</dt>
            <dd>{rupees(cart.subtotal)}</dd>
          </div>
          <div className={styles.saved}>
            <dt>Offer</dt>
            <dd>−{rupees(cart.discount)}</dd>
          </div>
        </dl>
      )}
      <p className={styles.total}>
        <span>{off ? 'To pay' : 'Total'}</span>
        <RollingNumber value={rupees(cart.total)} />
      </p>
    </>
  );
}
