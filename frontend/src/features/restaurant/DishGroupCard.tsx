import { useState } from 'react';
import type { Restaurant } from '../../api/types';
import { AddControl } from '../../components/AddControl';
import { DishImage } from '../../components/DishImage';
import { ArrivesIn, Rating, Spice } from '../../components/Facts';
import { RollingNumber } from '../../components/RollingNumber';
import { VegMark } from '../../components/VegMark';
import { variantLabel } from '../../lib/dishImage';
import { rupees } from '../../lib/format';
import { allergenLabel } from '../../lib/labels';
import { useCart } from '../cart/useCart';
import { asSaved, HeartButton } from '../saved/HeartButton';
import type { DishGroup } from './groupDishes';
import styles from './Restaurant.module.css';

interface Props {
  group: DishGroup;
  restaurant: Restaurant;
  canOrder: boolean;
}

/** One dish. Its versions are pills; the price, spice and allergens are always those of the chosen one. */
export function DishGroupCard({ group, restaurant, canOrder }: Props) {
  const { data: cart } = useCart();
  const inCart = (id: string) => cart?.items.find((line) => line.dish_id === id)?.quantity;
  // Opens on a version that is in the cart already, if there is one.
  const [chosen, setChosen] = useState(() => (group.options.find((dish) => inCart(dish.dish_id)) ?? group.options[0]!).dish_id);
  const dish = group.options.find((option) => option.dish_id === chosen) ?? group.options[0]!;

  return (
    <li className={styles.group} data-dish>
      <div className={styles.photo}>
        <DishImage name={group.name} />
        <HeartButton item={asSaved(dish, restaurant)} className={styles.heart} />
      </div>
      <div className={styles.about}>
        <h3>{group.name}</h3>
        <p className={styles.facts}>
          <VegMark type={dish.veg_type} />
          <Rating value={dish.rating} />
          <ArrivesIn minutes={dish.eta_minutes} />
        </p>
      </div>
      {group.options.length > 1 && (
        <fieldset className={styles.versions}>
          <legend className="visually-hidden">Version of {group.name}</legend>
          {group.options.map((option) => (
            <label key={option.dish_id}>
              <input
                type="radio"
                name={`${restaurant.restaurant_id}-${group.name}`}
                className="visually-hidden"
                checked={option.dish_id === dish.dish_id}
                onChange={() => setChosen(option.dish_id)}
              />
              <span>
                {variantLabel(option.name)} <small>{rupees(option.price)}</small>
                {inCart(option.dish_id) && (
                  <b>
                    {inCart(option.dish_id)}
                    <span className="visually-hidden"> in your cart</span>
                  </b>
                )}
              </span>
            </label>
          ))}
        </fieldset>
      )}
      <p className={styles.allergens}>
        <Spice level={dish.spice_level} />
        <span>
          {dish.allergens.length ? `Contains ${dish.allergens.map(allergenLabel).join(', ')}` : 'No allergens listed'}
        </span>
      </p>
      <div className={styles.buy}>
        <strong>
          <RollingNumber value={rupees(dish.price)} />
        </strong>
        <AddControl key={dish.dish_id} dish={dish} disabled={!canOrder} />
      </div>
    </li>
  );
}
