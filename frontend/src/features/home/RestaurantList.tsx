import { useQuery } from '@tanstack/react-query';
import { useRef } from 'react';
import { searchRestaurants } from '../../api/restaurants';
import { EmptyState, ErrorState, Loading } from '../../components/States';
import { useEnter } from '../../lib/motion';
import { useUser } from '../auth/useSession';
import { useOffers } from '../offers/useOffers';
import { RestaurantCard } from './RestaurantCard';
import styles from './Restaurants.module.css';
import { SearchForm } from './SearchForm';

export function RestaurantList() {
  const { city } = useUser();
  const list = useQuery({
    queryKey: ['search', city, '', 'all'],
    queryFn: ({ signal }) => searchRestaurants({ limit: 100, include_closed: true }, signal),
  });
  const offers = useOffers();
  const ref = useRef<HTMLElement>(null);
  useEnter(ref, list.isSuccess);

  // Server order is by rating; closed kitchens go to the end.
  const restaurants = [...(list.data?.restaurants ?? [])].sort((a, b) => Number(b.is_open) - Number(a.is_open));

  return (
    <section ref={ref} className={styles.section} aria-labelledby="restaurants-title">
      <div className={styles.head}>
        <h2 id="restaurants-title">Restaurants in {city}</h2>
        <SearchForm />
      </div>
      {list.isPending ? (
        <Loading label="Finding kitchens…" cards={6} />
      ) : list.isError ? (
        <ErrorState error={list.error} onRetry={() => void list.refetch()} />
      ) : !restaurants.length ? (
        <EmptyState title="No restaurants fit your diet and allergies here">
          <p>Check your choices in your profile.</p>
        </EmptyState>
      ) : (
        <ul className={styles.grid}>
          {restaurants.map((restaurant) => (
            <li key={restaurant.restaurant_id} data-enter>
              <RestaurantCard restaurant={restaurant} offer={offers?.get(restaurant.restaurant_id)} />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
