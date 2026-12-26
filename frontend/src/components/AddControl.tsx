import { Plus } from 'lucide-react';
import { cx } from '../lib/cx';
import { rupees } from '../lib/format';
import { useCartActions } from '../features/cart/CartProvider';
import { useCart, useSetQuantity } from '../features/cart/useCart';
import styles from './AddControl.module.css';
import { Button } from './Button';
import { QuantityStepper } from './QuantityStepper';

interface Props {
  dish: { dish_id: string; name: string; price: number };
  disabled?: boolean;
  /** A bare round plus, for the corner of a photo. */
  round?: boolean;
  /** For a coloured stage: a big button with the price on it. */
  stage?: boolean;
  className?: string;
}

/** Adds a dish; once it is in the cart, the same spot changes how many. */
export function AddControl({ dish, disabled, round, stage, className }: Props) {
  const { data: cart } = useCart();
  const { addDish, addingId } = useCartActions();
  const quantity = useSetQuantity();
  const line = cart?.items.find((item) => item.dish_id === dish.dish_id);
  const label = `Add ${dish.name}, ${rupees(dish.price)}`;
  const busy = addingId === dish.dish_id;

  return (
    <div className={cx(styles.control, className)}>
      {line ? (
        <QuantityStepper
          name={dish.name}
          quantity={line.quantity}
          disabled={quantity.isPending}
          onChange={(next) => quantity.mutate({ dishId: dish.dish_id, quantity: next })}
        />
      ) : round ? (
        <button
          type="button"
          className={styles.round}
          disabled={disabled || busy}
          aria-label={label}
          onClick={(event) => addDish(dish, event.currentTarget)}
        >
          <Plus aria-hidden size={22} strokeWidth={2.5} />
        </button>
      ) : (
        <Button
          variant={stage ? 'stage' : 'primary'}
          large={stage}
          disabled={disabled}
          busy={busy}
          icon={<Plus aria-hidden size={stage ? 22 : 18} strokeWidth={2.5} />}
          aria-label={label}
          onClick={(event) => addDish(dish, event.currentTarget)}
        >
          {stage ? `Add for ${rupees(dish.price)}` : 'Add'}
        </Button>
      )}
    </div>
  );
}
