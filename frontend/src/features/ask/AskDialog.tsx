import { useQuery } from '@tanstack/react-query';
import { ArrowRight, CornerDownLeft, Search, X } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { searchRestaurants } from '../../api/restaurants';
import { AddControl } from '../../components/AddControl';
import { DishImage } from '../../components/DishImage';
import { GenieMark } from '../../components/GenieMark';
import { useModal } from '../../components/useModal';
import { VegMark } from '../../components/VegMark';
import { baseDishName } from '../../lib/dishImage';
import { rupees } from '../../lib/format';
import { friendlyError } from '../../lib/messages';
import { PATHS, restaurantPath, searchPath } from '../../lib/paths';
import { useDebounced } from '../../lib/useDebounced';
import { useUser } from '../auth/useSession';
import styles from './Ask.module.css';

const IDEAS = ['Spicy veg under ₹300', 'Kuch meetha chahiye', 'Something light for lunch', 'Biryani that arrives fast'];
const SHOWN = 5;

/** Type once: Enter asks Genie, and matching dishes appear below, ready to add. */
export function AskDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const ref = useModal(open);

  return (
    <dialog
      ref={ref}
      className={styles.dialog}
      aria-label="Ask Genie or search for a dish"
      onClose={() => open && onClose()}
      onClick={(event) => event.target === ref.current && onClose()}
    >
      {open && <AskBox onClose={onClose} />}
    </dialog>
  );
}

function AskBox({ onClose }: { onClose: () => void }) {
  const navigate = useNavigate();
  const { city } = useUser();
  const [text, setText] = useState('');
  const wish = text.trim();
  const query = useDebounced(wish, 220);
  const search = useQuery({
    queryKey: ['search', city, query, 'instant'],
    queryFn: ({ signal }) => searchRestaurants({ query, limit: SHOWN }, signal),
    enabled: query.length > 1,
    placeholderData: (old) => old,
  });
  const found = query.length > 1 ? search.data : undefined;
  const dishes = (found?.restaurants ?? [])
    .flatMap((restaurant) => restaurant.matching_dishes.slice(0, 1).map((dish) => ({ dish, restaurant })))
    .slice(0, SHOWN);

  const ask = (message: string) => {
    onClose();
    void navigate(PATHS.genie, { state: message ? { message } : null });
  };

  return (
    <div className={styles.box}>
      <form
        className={styles.bar}
        onSubmit={(event) => {
          event.preventDefault();
          ask(wish);
        }}
      >
        <Search aria-hidden size={22} />
        <input
          autoFocus
          value={text}
          maxLength={200}
          autoComplete="off"
          enterKeyHint="go"
          aria-label="What do you feel like eating?"
          placeholder="What do you feel like eating?"
          onChange={(event) => setText(event.target.value)}
        />
        <button type="button" className={styles.close} onClick={onClose} aria-label="Close">
          <X aria-hidden size={20} />
        </button>
      </form>

      <div className={styles.results}>
        <button type="button" className={styles.genie} onClick={() => ask(wish)}>
          <GenieMark size={44} />
          <span>
            <strong>{wish ? `Ask Genie: “${wish}”` : 'Talk to Genie'}</strong>
            <small>Finds it, fills your cart, and waits for your yes.</small>
          </span>
          <kbd aria-hidden>
            Enter <CornerDownLeft size={14} />
          </kbd>
        </button>

        {!wish && (
          <div className={styles.ideas}>
            <h2>Try saying</h2>
            <ul>
              {IDEAS.map((idea) => (
                <li key={idea}>
                  <button type="button" onClick={() => ask(idea)}>
                    {idea}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}

        {wish.length > 1 && (
          <section className={styles.dishes} aria-label="Matching dishes" aria-busy={search.isFetching}>
            {search.isError ? (
              <p className={styles.quiet}>{friendlyError(search.error)}</p>
            ) : !found ? (
              <p className={styles.quiet}>Looking at menus near you…</p>
            ) : !dishes.length ? (
              <p className={styles.quiet}>No menu in {city} lists that. Genie can find something close.</p>
            ) : (
              <>
                <ul>
                  {dishes.map(({ dish, restaurant }) => (
                    <li key={dish.dish_id} data-dish>
                      <DishImage name={dish.name} className={styles.thumb} />
                      <p>
                        <Link to={restaurantPath(restaurant.restaurant_id, [baseDishName(dish.name)])} onClick={onClose}>
                          {dish.name}
                        </Link>
                        <small>
                          <VegMark type={dish.veg_type} small /> {restaurant.name} · {dish.eta_minutes} min
                        </small>
                      </p>
                      <strong>{rupees(dish.price)}</strong>
                      <AddControl round dish={dish} disabled={!restaurant.is_open} />
                    </li>
                  ))}
                </ul>
                <Link to={searchPath(query)} onClick={onClose} className={styles.all}>
                  See every place for “{query}” <ArrowRight aria-hidden size={18} />
                </Link>
              </>
            )}
          </section>
        )}
      </div>
    </div>
  );
}
