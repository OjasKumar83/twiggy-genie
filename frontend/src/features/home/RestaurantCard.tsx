import { Link } from 'react-router';
import type { Offer, RestaurantMatch } from '../../api/types';
import { DishImage } from '../../components/DishImage';
import { ArrivesIn, Rating } from '../../components/Facts';
import { PRICE_BANDS } from '../../lib/labels';
import { restaurantPath } from '../../lib/paths';
import { OfferRibbon } from '../offers/OfferRibbon';
import styles from './Restaurants.module.css';

export function RestaurantCard({ restaurant, offer }: { restaurant: RestaurantMatch; offer?: Offer }) {
  const soonest = Math.min(...restaurant.matching_dishes.map((dish) => dish.eta_minutes));
  return (
    <Link to={restaurantPath(restaurant.restaurant_id)} className={styles.card} data-closed={!restaurant.is_open || undefined}>
      <DishImage name={restaurant.matching_dishes[0]?.name ?? ''} className={styles.image} />
      <span className={styles.body}>
        <span className={styles.name}>{restaurant.name}</span>
        <span className={styles.soft}>
          {restaurant.cuisine} · {PRICE_BANDS[restaurant.price_band]}
        </span>
        {offer && restaurant.is_open && <OfferRibbon offer={offer} />}
        <span className={styles.facts}>
          <Rating value={restaurant.rating} />
          {restaurant.is_open ? (
            <ArrivesIn minutes={soonest} from />
          ) : (
            <strong className={styles.closed}>Closed now</strong>
          )}
        </span>
      </span>
    </Link>
  );
}
