import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Clock, Info, ShieldCheck } from 'lucide-react';
import { useParams, useSearchParams } from 'react-router';
import { getMenu } from '../../api/restaurants';
import { LinkButton } from '../../components/Button';
import { Rating } from '../../components/Facts';
import { Plate } from '../../components/Plate';
import { ErrorState, Loading, Notice } from '../../components/States';
import { plural } from '../../lib/format';
import { PRICE_BANDS } from '../../lib/labels';
import { mealAt } from '../../lib/meals';
import { friendlyNotes } from '../../lib/messages';
import { PATHS } from '../../lib/paths';
import { bestPlate, DEFAULT_TONE, toneFor } from '../../lib/plates';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useMediaQuery } from '../../lib/useMediaQuery';
import { useUser } from '../auth/useSession';
import { CartPanel } from '../cart/CartPanel';
import { OfferRibbon } from '../offers/OfferRibbon';
import { useOffers } from '../offers/useOffers';
import { Stage } from '../table/Stage';
import { DishGroupCard } from './DishGroupCard';
import { type DishGroup, groupDishes } from './groupDishes';
import styles from './Restaurant.module.css';

export function RestaurantPage() {
  const { restaurantId = '' } = useParams();
  const [params] = useSearchParams();
  const { city } = useUser();
  const wide = useMediaQuery('(min-width: 68rem)');
  const menu = useQuery({ queryKey: ['menu', restaurantId], queryFn: () => getMenu(restaurantId), staleTime: 5 * 60_000 });
  const offers = useOffers();
  useDocumentTitle(menu.data?.restaurant.name ?? 'Menu');

  if (menu.isPending) {
    return (
      <div className={`wrap ${styles.waiting}`}>
        <Loading label="Opening the menu…" cards={6} />
      </div>
    );
  }
  if (menu.isError) {
    return (
      <div className={`wrap ${styles.waiting}`}>
        <Back />
        <ErrorState error={menu.error} onRetry={() => void menu.refetch()} />
      </div>
    );
  }

  const { restaurant, dishes, hidden_unsafe_dishes: hidden, note } = menu.data;
  const searched = params.getAll('dish');
  const meal = mealAt();
  const wanted = searched.length ? searched : meal.dishes;
  const groups = groupDishes(dishes);
  const picked = groups.filter((group) => wanted.includes(group.name)).slice(0, searched.length ? undefined : 2);
  const rest = groups.filter((group) => !picked.includes(group));
  const [opens, closes] = restaurant.open_hours.split('-');
  const elsewhere = restaurant.city !== city;
  const canOrder = restaurant.is_open && !elsewhere;
  const offer = offers?.get(restaurant.restaurant_id);

  const section = (title: string, list: DishGroup[]) => (
    <section>
      <h2 className={styles.sectionTitle}>{title}</h2>
      <ul className={styles.groups} data-single={list.length === 1 || undefined}>
        {list.map((group) => (
          <DishGroupCard key={group.name} group={group} restaurant={restaurant} canOrder={canOrder} />
        ))}
      </ul>
    </section>
  );

  // The plate in the banner is a dish that was searched for, or the first with a cut-out.
  const star = bestPlate([...picked, ...groups].map((group) => group.name));

  return (
    <>
      <Stage tone={star ? toneFor(star) : DEFAULT_TONE} className={styles.banner} underHeader aria-labelledby="place">
        <div className={`wrap ${styles.bannerInner}`}>
          <Back />
          <div className={styles.header}>
            <h1 id="place">{restaurant.name}</h1>
            <p>
              {restaurant.cuisine} · {PRICE_BANDS[restaurant.price_band]}
            </p>
            <p className={styles.bannerFacts}>
              <span className={styles.badge} data-open={restaurant.is_open}>
                {restaurant.is_open ? 'Open now' : 'Closed now'}
              </span>
              <Rating value={restaurant.rating} />
              <span className={styles.hours}>
                <Clock aria-hidden size={15} /> {opens} to {closes}
              </span>
            </p>
            {offer && canOrder && <OfferRibbon offer={offer} detail />}
          </div>
          {star && <Plate name={star} className={styles.star} />}
        </div>
      </Stage>

      <div className={`wrap ${styles.page}`}>
        {!restaurant.is_open && <Notice tone="warn">This kitchen is closed, so you can’t order from it right now.</Notice>}
        {elsewhere && (
          <Notice tone="warn">
            This restaurant is in {restaurant.city}, too far to deliver to {city}.
          </Notice>
        )}
        {hidden > 0 && (
          <Notice tone="success" icon={<ShieldCheck aria-hidden size={22} />}>
            We hid {plural(hidden, 'dish', 'dishes')} that {hidden === 1 ? 'doesn’t' : 'don’t'} fit your diet or allergies.
          </Notice>
        )}
        {friendlyNotes(note).map((text) => (
          <Notice key={text} icon={<Info aria-hidden size={22} />}>
            {text}
          </Notice>
        ))}

        <div className={styles.columns}>
          <div className={styles.menu}>
            {!groups.length && <p>Nothing on this menu fits your diet and allergies.</p>}
            {picked.length > 0 && section(searched.length ? 'You were looking for' : meal.title, picked)}
            {rest.length > 0 && section(picked.length ? 'Rest of the menu' : 'Full menu', rest)}
          </div>
          {wide && (
            <aside className={styles.cart} aria-labelledby="cart-title">
              <h2 id="cart-title">Your cart</h2>
              <CartPanel />
            </aside>
          )}
        </div>
      </div>
    </>
  );
}

const Back = () => (
  <LinkButton to={PATHS.home} variant="quiet" className={styles.back} icon={<ArrowLeft aria-hidden size={20} />}>
    All kitchens
  </LinkButton>
);
