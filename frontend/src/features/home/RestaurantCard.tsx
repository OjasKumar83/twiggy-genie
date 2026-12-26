import { Link } from 'react-router';
import type { Offer, RestaurantMatch } from '../../api/types';
import { DishImage } from '../../components/DishImage';
import { ArrivesIn, Rating } from '../../components/Facts';
import { baseDishName } from '../../lib/dishImage';
import { PRICE_BANDS } from '../../lib/labels';
import { restaurantPath } from '../../lib/paths';
import { OfferRibbon } from '../offers/OfferRibbon';
import { soonest } from './filters';
import styles from './Restaurants.module.css';

const STRIPS = 3;

/** Three of the kitchen's dishes side by side. The one under the pointer opens. */
export function RestaurantCard({ restaurant, offer }: { restaurant: RestaurantMatch; offer?: Offer }) {
  const dishes = [...new Set(restaurant.matching_dishes.map((dish) => baseDishName(dish.name)))].slice(0, STRIPS);
  return (
    <Link
      to={restaurantPath(restaurant.restaurant_id)}
      className={styles.card}
      data-closed={!restaurant.is_open || undefined}
      viewTransition
    >
      <span className={styles.strips} data-photos aria-hidden>
        {dishes.map((name) => (
          <span key={name} className={styles.strip} data-photo>
            <DishImage name={name} />
            <span>{name}</span>
          </span>
        ))}
        {offer && restaurant.is_open && <OfferRibbon offer={offer} />}
      </span>
      <span className={styles.line}>
        <span className={styles.name}>{restaurant.name}</span>
        <Rating value={restaurant.rating} />
      </span>
      <span className={styles.soft}>
        <span>
          {restaurant.cuisine} · {PRICE_BANDS[restaurant.price_band]}
        </span>
        {restaurant.is_open ? (
          <ArrivesIn minutes={soonest(restaurant)} from />
        ) : (
          <strong className={styles.closed}>Closed now</strong>
        )}
      </span>
      {offer && restaurant.is_open && <span className="visually-hidden">Offer: {offer.title}</span>}
    </Link>
  );
}
