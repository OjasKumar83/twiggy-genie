import { Plus } from 'lucide-react';
import type { Restaurant } from '../../api/types';
import { Button } from '../../components/Button';
import { DishImage } from '../../components/DishImage';
import { ArrivesIn, Rating, Spice } from '../../components/Facts';
import { QuantityStepper } from '../../components/QuantityStepper';
import { VegMark } from '../../components/VegMark';
import { variantLabel } from '../../lib/dishImage';
import { plural, rupees } from '../../lib/format';
import { allergenLabel } from '../../lib/labels';
import { useCartActions } from '../cart/CartProvider';
import { useCart, useSetQuantity } from '../cart/useCart';
import { asSaved, HeartButton } from '../saved/HeartButton';
import type { DishGroup } from './groupDishes';
import styles from './Restaurant.module.css';

interface Props {
  group: DishGroup;
  restaurant: Restaurant;
  canOrder: boolean;
}

export function DishGroupCard({ group, restaurant, canOrder }: Props) {
  const { data: cart } = useCart();
  const { addDish, addingId } = useCartActions();
  const quantity = useSetQuantity();
  const vegType = group.options[0]!.veg_type;
  const sameType = group.options.every((dish) => dish.veg_type === vegType);

  return (
    <li className={styles.group} data-enter>
      <DishImage name={group.name} className={styles.photo} />
      <div className={styles.groupHead}>
        <h3>{group.name}</h3>
        <p className={styles.facts}>
          {sameType && <VegMark type={vegType} />}
          <Rating value={group.rating} />
          <span>{plural(group.options.length, 'choice')}</span>
        </p>
      </div>
      <ul>
        {group.options.map((dish) => {
          const label = variantLabel(dish.name);
          const inCart = cart?.items.find((line) => line.dish_id === dish.dish_id);
          return (
            <li key={dish.dish_id} className={styles.option}>
              <p className={styles.price}>
                <span>{label}</span>
                <strong>{rupees(dish.price)}</strong>
              </p>
              <div className={styles.action}>
                {inCart ? (
                  <QuantityStepper
                    name={dish.name}
                    quantity={inCart.quantity}
                    disabled={quantity.isPending}
                    onChange={(next) => quantity.mutate({ dishId: dish.dish_id, quantity: next })}
                  />
                ) : (
                  <Button
                    variant="secondary"
                    disabled={!canOrder}
                    busy={addingId === dish.dish_id}
                    icon={<Plus aria-hidden size={20} />}
                    onClick={() => addDish(dish)}
                    aria-label={`Add ${dish.name}, ${rupees(dish.price)}`}
                  >
                    Add
                  </Button>
                )}
              </div>
              <div className={styles.details}>
                <p className={styles.facts}>
                  {!sameType && <VegMark type={dish.veg_type} />}
                  <Spice level={dish.spice_level} />
                  <ArrivesIn minutes={dish.eta_minutes} />
                </p>
                <div className={styles.foot}>
                  <p className={styles.allergens}>
                    {dish.allergens.length
                      ? `Contains: ${dish.allergens.map(allergenLabel).join(', ')}`
                      : 'No allergens listed'}
                  </p>
                  <HeartButton item={asSaved(dish, restaurant)} />
                </div>
              </div>
            </li>
          );
        })}
      </ul>
    </li>
  );
}
