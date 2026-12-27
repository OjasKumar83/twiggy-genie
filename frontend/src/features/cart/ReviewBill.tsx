import { ArrowLeft, ShieldAlert } from 'lucide-react';
import { Link } from 'react-router';
import { ApiError } from '../../api/http';
import { Bill } from '../../components/Bill';
import { Button, LinkButton } from '../../components/Button';
import { Notice } from '../../components/States';
import { rupees } from '../../lib/format';
import { friendlyError } from '../../lib/messages';
import { PATHS } from '../../lib/paths';
import styles from './Cart.module.css';
import type { Checkout } from './useCheckout';

const CART_CONFLICTS = new Set(['ALLERGEN_CONFLICT', 'DIET_CONFLICT']);

interface ProblemProps {
  checkout: Checkout;
  onLeave?: () => void;
}

/** What went wrong with the bill or the order, if anything did. */
export function CheckoutProblem({ checkout, onLeave }: ProblemProps) {
  if (!checkout.error) return null;
  return (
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
}

interface ReviewProps extends ProblemProps {
  review: NonNullable<Checkout['review']>;
  backLabel?: string;
}

/** The full bill and the one button that orders it, for a cart or a group order. */
export function ReviewBill({ checkout, review, onLeave, backLabel = 'Change my cart' }: ReviewProps) {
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
        <CheckoutProblem checkout={checkout} onLeave={onLeave} />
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
          {secondAsk ? 'No, go back' : backLabel}
        </Button>
      </div>
    </Bill>
  );
}
