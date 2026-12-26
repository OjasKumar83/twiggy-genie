import { Link } from 'react-router';
import type { SavedDish } from '../api/types';
import { HeartButton } from '../features/saved/HeartButton';
import { baseDishName } from '../lib/dishImage';
import { rupees } from '../lib/format';
import { restaurantPath } from '../lib/paths';
import { AddControl } from './AddControl';
import styles from './DishCard.module.css';
import { DishImage } from './DishImage';
import { ArrivesIn, Rating } from './Facts';
import { VegMark } from './VegMark';

/** One dish you can add on the spot. The photo and name open its menu. */
export function DishCard({ dish }: { dish: SavedDish }) {
  return (
    <li className={styles.card} data-dish data-closed={!dish.is_open || undefined}>
      <div className={styles.photo}>
        <DishImage name={dish.name} className={styles.image} />
        <HeartButton item={dish} className={styles.heart} />
        <AddControl round dish={dish} disabled={!dish.is_open} className={styles.add} />
      </div>
      <p className={styles.top}>
        <Link to={restaurantPath(dish.restaurant_id, [baseDishName(dish.name)])}>{dish.name}</Link>
        <strong>{rupees(dish.price)}</strong>
      </p>
      <p className={styles.place}>
        <VegMark type={dish.veg_type} small /> {dish.restaurant_name}
      </p>
      <p className={styles.facts}>
        {dish.is_open ? (
          <>
            <Rating value={dish.rating} />
            <ArrivesIn minutes={dish.eta_minutes} />
          </>
        ) : (
          <strong className={styles.closed}>Closed now</strong>
        )}
      </p>
    </li>
  );
}
