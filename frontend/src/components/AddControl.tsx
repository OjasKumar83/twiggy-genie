import { Plus } from 'lucide-react';
import { cx } from '../lib/cx';
import { rupees } from '../lib/format';
import { useCartActions } from '../features/cart/CartProvider';
import { useCart, useSetQuantity } from '../features/cart/useCart';
import styles from './AddControl.module.css';
import { Button } from './Button';
import { QuantityStepper } from './QuantityStepper';

interface Look {
  dish: { dish_id: string; name: string; price: number };
  disabled?: boolean;
  /** A bare round plus, for the corner of a photo. */
  round?: boolean;
  /** For a coloured stage: a big button with the price on it. */
  stage?: boolean;
  className?: string;
}

interface ButtonProps extends Look {
  quantity: number;
  /** The first one is being added. */
  adding: boolean;
  /** The quantity is being changed. */
  changing: boolean;
  onAdd: (from: Element) => void;
  onChange: (quantity: number) => void;
}

/** Adds a dish; once it is in, the same spot changes how many. */
export function AddButton({ dish, quantity, adding, changing, disabled, round, stage, className, onAdd, onChange }: ButtonProps) {
  const label = `Add ${dish.name}, ${rupees(dish.price)}`;
  return (
    <div className={cx(styles.control, className)}>
      {quantity > 0 ? (
        <QuantityStepper name={dish.name} quantity={quantity} disabled={changing} onChange={onChange} />
      ) : round ? (
        <button
          type="button"
          className={styles.round}
          disabled={disabled || adding}
          aria-label={label}
          onClick={(event) => onAdd(event.currentTarget)}
        >
          <Plus aria-hidden size={22} strokeWidth={2.5} />
        </button>
      ) : (
        <Button
          variant={stage ? 'stage' : 'primary'}
          large={stage}
          disabled={disabled}
          busy={adding}
          icon={<Plus aria-hidden size={stage ? 22 : 18} strokeWidth={2.5} />}
          aria-label={label}
          onClick={(event) => onAdd(event.currentTarget)}
        >
          {stage ? `Add for ${rupees(dish.price)}` : 'Add'}
        </Button>
      )}
    </div>
  );
}

/** The add button for the user's own cart. */
export function AddControl(look: Look) {
  const { dish } = look;
  const { data: cart } = useCart();
  const { addDish, addingId } = useCartActions();
  const change = useSetQuantity();
  return (
    <AddButton
      {...look}
      quantity={cart?.items.find((item) => item.dish_id === dish.dish_id)?.quantity ?? 0}
      adding={addingId === dish.dish_id}
      changing={change.isPending}
      onAdd={(from) => addDish(dish, from)}
      onChange={(quantity) => change.mutate({ dishId: dish.dish_id, quantity })}
    />
  );
}
