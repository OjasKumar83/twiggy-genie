import { ArrowLeft, ArrowRight, Search } from 'lucide-react';
import { useRef, useState } from 'react';
import { AddControl } from '../../components/AddControl';
import { LinkButton } from '../../components/Button';
import { ArrivesIn, Rating } from '../../components/Facts';
import { mealAt } from '../../lib/meals';
import { restaurantPath } from '../../lib/paths';
import { DEFAULT_TONE, platesFirst, toneFor } from '../../lib/plates';
import { useAsk } from '../ask/AskProvider';
import { PlateTable, type TableHandle } from '../table/PlateTable';
import { Stage } from '../table/Stage';
import styles from './Hero.module.css';
import { pickDishes } from './picks';
import { useKitchens } from './useKitchens';

const ON_THE_TABLE = 8;

/** A table of dishes that can be ordered right now. Turn it, and the screen takes the colour of what is in front. */
export function Hero({ name }: { name: string }) {
  const meal = mealAt();
  const ask = useAsk();
  const table = useRef<TableHandle>(null);
  const [front, setFront] = useState(0);
  const { data: kitchens, isPending } = useKitchens();
  const found = kitchens && pickDishes(platesFirst(meal.dishes), kitchens, ON_THE_TABLE);
  const picks = found?.length ? found : null;
  const pick = picks?.[front % picks.length];
  const title = pick?.name ?? (isPending ? 'Laying the table' : 'What sounds good?');

  return (
    <Stage tone={pick ? toneFor(pick.name) : DEFAULT_TONE} className={styles.hero} underHeader aria-labelledby="hero-title">
      <PlateTable ref={table} dishes={picks?.map((one) => one.name) ?? null} onFront={setFront} />
      <div className={`wrap ${styles.over}`}>
        <div className={styles.copy} style={{ '--lines': title.split(' ').length } as React.CSSProperties} data-dish data-picture="[data-front] img">
          <h1 id="hero-title" className={styles.greeting}>
            {meal.greeting}, {name}
          </h1>
          <div aria-live="polite" className={styles.dish}>
            <h2 key={title} className={styles.name}>
              {title.split(' ').map((word, index) => (
                <span key={word} style={{ '--i': index } as React.CSSProperties}>
                  <span>{word} </span>
                </span>
              ))}
            </h2>
            {pick && (
              <p key={pick.dish.dish_id} className={styles.facts}>
                <span>{pick.restaurant.name}</span>
                <Rating value={pick.dish.rating} />
                <ArrivesIn minutes={pick.dish.eta_minutes} />
              </p>
            )}
          </div>
          <div className={styles.actions}>
            {pick && picks && (
              <>
                <AddControl key={pick.dish.dish_id} stage dish={pick.dish} />
                <LinkButton variant="quiet" to={restaurantPath(pick.restaurant.restaurant_id, [pick.name])}>
                  See the menu
                </LinkButton>
                {picks.length > 1 && (
                  <div className={styles.turn} role="group" aria-label="Turn the table">
                    <button type="button" onClick={() => table.current?.turn(-1)} aria-label="Previous dish">
                      <ArrowLeft aria-hidden size={20} />
                    </button>
                    <button type="button" onClick={() => table.current?.turn(1)} aria-label="Next dish">
                      <ArrowRight aria-hidden size={20} />
                    </button>
                  </div>
                )}
              </>
            )}
          </div>
          <button type="button" className={styles.ask} onClick={ask}>
            <Search aria-hidden size={22} />
            <span>
              Or tell Genie: <em>“spicy veg under ₹300”</em>
            </span>
          </button>
        </div>
      </div>
    </Stage>
  );
}
