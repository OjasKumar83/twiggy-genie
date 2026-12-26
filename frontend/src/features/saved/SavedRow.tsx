import { Plus } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router';
import { Button } from '../../components/Button';
import { DishImage } from '../../components/DishImage';
import { VegMark } from '../../components/VegMark';
import { baseDishName } from '../../lib/dishImage';
import { rupees } from '../../lib/format';
import { restaurantPath } from '../../lib/paths';
import { useCartActions } from '../cart/CartProvider';
import cards from '../home/SeasonDishes.module.css';
import { HeartButton } from './HeartButton';
import styles from './Saved.module.css';
import { useSaved } from './useSaved';

const FIRST = 3;

/** The dishes behind the hearts. Not there at all until something is saved. */
export function SavedRow() {
  const { data } = useSaved();
  const { addDish, addingId } = useCartActions();
  const [all, setAll] = useState(false);
  if (!data?.length) return null;
  const shown = all ? data : data.slice(0, FIRST);

  return (
    <section aria-labelledby="saved-title" className={cards.section}>
      <h2 id="saved-title">Saved</h2>
      <ul className={cards.grid}>
        {shown.map((dish) => (
          <li key={dish.dish_id} className={styles.item} data-closed={!dish.is_open || undefined}>
            <Link
              className={styles.top}
              to={restaurantPath(dish.restaurant_id, [baseDishName(dish.name)])}
            >
              <DishImage name={dish.name} className={styles.photo} />
              <span className={styles.text}>
                <span className={cards.name}>{dish.name}</span>
                <span className={cards.meta}>
                  <strong>{rupees(dish.price)}</strong>
                  <VegMark type={dish.veg_type} />
                </span>
                <span className={cards.place}>{dish.restaurant_name}</span>
                {!dish.is_open && <strong className={styles.closed}>Closed now</strong>}
              </span>
            </Link>
            <div className={styles.actions}>
              <HeartButton item={dish} />
              <Button
                variant="secondary"
                disabled={!dish.is_open}
                busy={addingId === dish.dish_id}
                icon={<Plus aria-hidden size={20} />}
                aria-label={`Add ${dish.name}, ${rupees(dish.price)}`}
                onClick={() => addDish(dish)}
              >
                Add
              </Button>
            </div>
          </li>
        ))}
      </ul>
      {data.length > FIRST && (
        <div>
          <Button variant="quiet" onClick={() => setAll(!all)}>
            {all ? 'Show fewer' : `Show all ${data.length} saved`}
          </Button>
        </div>
      )}
    </section>
  );
}
