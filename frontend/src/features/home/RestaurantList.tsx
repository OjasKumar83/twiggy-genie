import { useRef, useState } from 'react';
import { Ambient } from '../../components/Ambient';
import { Button } from '../../components/Button';
import { EmptyState, ErrorState, Loading } from '../../components/States';
import { plural } from '../../lib/format';
import { useReflow } from '../../lib/useReflow';
import { useUser } from '../auth/useSession';
import { useOffers } from '../offers/useOffers';
import { applyFilters, type Filters, NO_FILTERS, timeRange } from './filters';
import { RestaurantCard } from './RestaurantCard';
import { RestaurantFilters } from './RestaurantFilters';
import styles from './Restaurants.module.css';
import { useKitchens } from './useKitchens';

export function RestaurantList() {
  const { city } = useUser();
  const [filters, setFilters] = useState(NO_FILTERS);
  const list = useKitchens();
  const offers = useOffers();
  const grid = useRef<HTMLUListElement>(null);
  const remember = useReflow(grid);

  const change = (changes: Partial<Filters>) => {
    remember();
    setFilters((old) => ({ ...old, ...changes }));
  };

  // Server order is by rating; closed kitchens go to the end.
  const all = (list.data ?? []).toSorted((a, b) => Number(b.is_open) - Number(a.is_open));
  const shown = applyFilters(all, filters, offers);

  return (
    <section className={styles.section} aria-labelledby="restaurants-title">
      <div className={styles.head}>
        <h2 id="restaurants-title">Kitchens in {city}</h2>
        {list.isSuccess && (
          <p className={styles.soft} role="status">
            {shown.length === all.length ? plural(all.length, 'kitchen') : `${shown.length} of ${all.length}`}
          </p>
        )}
      </div>
      {list.isPending ? (
        <Loading label="Finding kitchens…" cards={6} />
      ) : list.isError ? (
        <ErrorState error={list.error} onRetry={() => void list.refetch()} />
      ) : !all.length ? (
        <EmptyState title="No restaurants fit your diet and allergies here">
          <p>Check your choices in your profile.</p>
        </EmptyState>
      ) : (
        <>
          <RestaurantFilters
            filters={filters}
            onChange={change}
            cuisines={[...new Set(all.map((restaurant) => restaurant.cuisine))].sort()}
            range={timeRange(all)}
          />
          {!shown.length && (
            <EmptyState title="No kitchen fits all of that">
              <Button variant="secondary" onClick={() => change(NO_FILTERS)}>
                Clear the filters
              </Button>
            </EmptyState>
          )}
          <Ambient>
            <ul ref={grid} className={styles.grid}>
              {shown.map((restaurant) => (
                <li key={restaurant.restaurant_id} data-flip-id={restaurant.restaurant_id}>
                  <RestaurantCard restaurant={restaurant} offer={offers?.get(restaurant.restaurant_id)} />
                </li>
              ))}
            </ul>
          </Ambient>
        </>
      )}
    </section>
  );
}
