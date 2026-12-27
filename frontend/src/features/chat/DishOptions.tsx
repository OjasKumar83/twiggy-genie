import type { DishOption } from '../../api/chat';
import { DishImage } from '../../components/DishImage';
import { ArrivesIn, Rating } from '../../components/Facts';
import { VegMark } from '../../components/VegMark';
import { rupees } from '../../lib/format';
import { baseDishName, variantLabel } from '../../lib/dishImage';
import { useRoomOf } from '../room/Backdrop';
import styles from './Chat.module.css';

interface Props {
  title: string;
  dishes: DishOption[];
  disabled: boolean;
  onPick: (dish: DishOption) => void;
}

/** Dishes to choose from. The numbers let people say "the second one" instead of tapping. */
export function DishOptions({ title, dishes, disabled, onPick }: Props) {
  useRoomOf(dishes[0]?.name);
  return (
    <section className={styles.options} aria-label={title}>
      <h2>{title}</h2>
      <ol>
        {dishes.map((dish) => (
          <li key={dish.dish_id}>
            <button type="button" disabled={disabled} onClick={() => onPick(dish)}>
              <span className={styles.photo}>
                <DishImage name={dish.name} />
                <b aria-hidden>{dish.number}</b>
                {dish.badge && <em>{dish.badge}</em>}
              </span>
              <strong>{baseDishName(dish.name)}</strong>
              <small>
                {variantLabel(dish.name)} · {dish.restaurant}
              </small>
              <span className={styles.optionFacts}>
                <b>{rupees(dish.price)}</b>
                <ArrivesIn minutes={dish.eta_minutes} />
                <Rating value={dish.rating} />
              </span>
              <VegMark type={dish.veg_type} />
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}
