import { type ReactNode, useState } from 'react';
import type { Dish, Restaurant } from '../../api/types';
import { DishImage } from '../../components/DishImage';
import { ArrivesIn, Rating, Spice } from '../../components/Facts';
import { RollingNumber } from '../../components/RollingNumber';
import { VegMark } from '../../components/VegMark';
import { variantLabel } from '../../lib/dishImage';
import { rupees } from '../../lib/format';
import { allergenLabel } from '../../lib/labels';
import { asSaved, HeartButton } from '../saved/HeartButton';
import type { DishGroup } from './groupDishes';
import styles from './Restaurant.module.css';

/** What the menu is filling: the user's cart, or their part of a group order. */
export interface MenuBasket {
  quantityOf: (dishId: string) => number;
  control: (dish: Dish) => ReactNode;
  /** A group order goes to the host, so the time to this user's own address would be wrong. */
  hideTime?: boolean;
}

interface Props {
  group: DishGroup;
  restaurant: Restaurant;
  basket: MenuBasket;
}

/** One dish. Its versions are pills; the price, spice and allergens are always those of the chosen one. */
export function DishGroupCard({ group, restaurant, basket }: Props) {
  const { quantityOf, control, hideTime } = basket;
  // Opens on a version that has been chosen already, if there is one.
  const [chosen, setChosen] = useState(() => (group.options.find((dish) => quantityOf(dish.dish_id)) ?? group.options[0]!).dish_id);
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
          {!hideTime && <ArrivesIn minutes={dish.eta_minutes} />}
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
                {quantityOf(option.dish_id) > 0 && (
                  <b>
                    {quantityOf(option.dish_id)}
                    <span className="visually-hidden"> chosen</span>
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
        {control(dish)}
      </div>
    </li>
  );
}
