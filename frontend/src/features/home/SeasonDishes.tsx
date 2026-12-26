import { ArrowRight } from 'lucide-react';
import { useRef } from 'react';
import { Link } from 'react-router';
import { DishImage } from '../../components/DishImage';
import { ArrivesIn } from '../../components/Facts';
import { ErrorState, Loading } from '../../components/States';
import { VegMark } from '../../components/VegMark';
import { rupees } from '../../lib/format';
import { mealAt, mealDishes } from '../../lib/meals';
import { useEnter } from '../../lib/motion';
import { restaurantPath } from '../../lib/paths';
import { useSeason } from '../../seasons/SeasonProvider';
import { useUser } from '../auth/useSession';
import { asSaved, HeartButton } from '../saved/HeartButton';
import styles from './SeasonDishes.module.css';
import { type DishPick, useSuggestions } from './useSuggestions';

const PER_ROW = 3;

/** Two short rows: what suits this hour, then what suits this time of year. */
export function SeasonDishes() {
  const { season } = useSeason();
  const { city } = useUser();
  const meal = mealAt();
  const forNow = useSuggestions(mealDishes(meal, season.dishes), city, PER_ROW);
  const shown = new Set(forNow.data?.map((pick) => pick.name));
  // Waits for the first row, so no dish is shown twice.
  const forSeason = useSuggestions(
    season.dishes.filter((dish) => !shown.has(dish)),
    city,
    PER_ROW,
    !forNow.isPending,
  );

  return (
    <>
      <Row id="meal" title={meal.title} state={forNow} />
      <Row id="season" title={season.dishesTitle} state={forSeason} />
    </>
  );
}

interface RowProps {
  id: string;
  title: string;
  state: ReturnType<typeof useSuggestions>;
}

function Row({ id, title, state }: RowProps) {
  const { data: picks, isPending, error, refetch } = state;
  const ref = useRef<HTMLElement>(null);
  useEnter(ref, picks ? title : 'loading');

  if (picks && !picks.length) return null;

  return (
    <section ref={ref} aria-labelledby={`${id}-title`} className={styles.section}>
      <h2 id={`${id}-title`}>{title}</h2>
      {isPending ? (
        <Loading label="Finding dishes near you…" cards={PER_ROW} />
      ) : !picks ? (
        <ErrorState error={error} onRetry={() => void refetch()} />
      ) : (
        <ul className={styles.grid}>
          {picks.map((pick) => (
            <Card key={pick.name} {...pick} />
          ))}
        </ul>
      )}
    </section>
  );
}

function Card({ name, dish, restaurant }: DishPick) {
  return (
    <li className={styles.item} data-enter>
      <Link className={styles.card} to={restaurantPath(restaurant.restaurant_id, [name])}>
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
      {/* Beside the link, not inside it: a button cannot live in a link. */}
      <HeartButton item={asSaved(dish, restaurant)} className={styles.heart} />
    </li>
  );
}
