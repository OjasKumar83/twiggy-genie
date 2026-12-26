import { ArrowRight } from 'lucide-react';
import { useRef } from 'react';
import { Link } from 'react-router';
import { DishImage } from '../../components/DishImage';
import { ArrivesIn } from '../../components/Facts';
import { ErrorState, Loading } from '../../components/States';
import { VegMark } from '../../components/VegMark';
import { rupees } from '../../lib/format';
import { useEnter } from '../../lib/motion';
import { useSeason } from '../../seasons/SeasonProvider';
import { useUser } from '../auth/useSession';
import styles from './SeasonDishes.module.css';
import { useSeasonDishes } from './useSeasonDishes';

export function SeasonDishes() {
  const { season } = useSeason();
  const { city } = useUser();
  const { picks, pending, error, retry } = useSeasonDishes(season.dishes, city);
  const ref = useRef<HTMLElement>(null);
  useEnter(ref, pending ? 'loading' : season.id);

  if (!pending && !picks.length && !error) return null;

  return (
    <section ref={ref} aria-labelledby="season-title" className={styles.section}>
      <h2 id="season-title">{season.dishesTitle}</h2>
      {pending ? (
        <Loading label="Finding dishes near you…" cards={3} />
      ) : error && !picks.length ? (
        <ErrorState error={error} onRetry={retry} />
      ) : (
        <ul className={styles.grid}>
          {picks.map(({ name, dish, restaurant }) => (
            <li key={name} data-enter>
              <Link
                className={styles.card}
                to={`/restaurants/${restaurant.restaurant_id}?dish=${encodeURIComponent(name)}`}
              >
                <DishImage name={name} className={styles.image} />
                <span className={styles.body}>
                  <span className={styles.name}>{name}</span>
                  <span className={styles.meta}>
                    <strong>{rupees(dish.price)}</strong>
                    <VegMark type={dish.veg_type} />
                  </span>
                  <span className={styles.place}>{restaurant.name}</span>
                  <span className={styles.meta}>
                    <ArrivesIn minutes={dish.eta_minutes} />
                  </span>
                  <span className={styles.go}>
                    See this dish <ArrowRight aria-hidden size={20} />
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
