import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, Clock, Info, ShieldCheck } from 'lucide-react';
import { useRef } from 'react';
import { useParams, useSearchParams } from 'react-router';
import { getMenu } from '../../api/restaurants';
import { LinkButton } from '../../components/Button';
import { Rating } from '../../components/Facts';
import { ErrorState, Loading, Notice } from '../../components/States';
import { plural } from '../../lib/format';
import { PRICE_BANDS } from '../../lib/labels';
import { friendlyNotes } from '../../lib/messages';
import { useEnter } from '../../lib/motion';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useMediaQuery } from '../../lib/useMediaQuery';
import { useSeason } from '../../seasons/SeasonProvider';
import { useUser } from '../auth/useSession';
import { CartPanel } from '../cart/CartPanel';
import { OfferRibbon } from '../offers/OfferRibbon';
import { useOffers } from '../offers/useOffers';
import { DishGroupCard } from './DishGroupCard';
import { type DishGroup, groupDishes } from './groupDishes';
import styles from './Restaurant.module.css';

export function RestaurantPage() {
  const { restaurantId = '' } = useParams();
  const [params] = useSearchParams();
  const { season } = useSeason();
  const { city } = useUser();
  const wide = useMediaQuery('(min-width: 68rem)');
  const menu = useQuery({ queryKey: ['menu', restaurantId], queryFn: () => getMenu(restaurantId) });
  const offers = useOffers();
  const ref = useRef<HTMLDivElement>(null);
  useEnter(ref, menu.isSuccess);
  useDocumentTitle(menu.data?.restaurant.name ?? 'Menu');

  const back = (
    <div>
      <LinkButton to={PATHS.home} variant="quiet" icon={<ArrowLeft aria-hidden size={22} />}>
        All restaurants
      </LinkButton>
    </div>
  );

  if (menu.isPending) return <Loading label="Opening the menu…" cards={4} />;
  if (menu.isError) {
    return (
      <>
        {back}
        <ErrorState error={menu.error} onRetry={() => void menu.refetch()} />
      </>
    );
  }

  const { restaurant, dishes, hidden_unsafe_dishes: hidden, note } = menu.data;
  const searched = params.getAll('dish');
  const wanted = searched.length ? searched : season.dishes;
  const groups = groupDishes(dishes);
  const picked = groups.filter((group) => wanted.includes(group.name)).slice(0, searched.length ? undefined : 2);
  const rest = groups.filter((group) => !picked.includes(group));
  const [opens, closes] = restaurant.open_hours.split('-');
  const elsewhere = restaurant.city !== city;
  const offer = offers?.get(restaurant.restaurant_id);

  const section = (title: string, list: DishGroup[]) => (
    <section>
      <h2 className={styles.sectionTitle}>{title}</h2>
      <ul className={styles.groups} data-single={list.length === 1 || undefined}>
        {list.map((group) => (
          <DishGroupCard
            key={group.name}
            group={group}
            restaurant={restaurant}
            canOrder={restaurant.is_open && !elsewhere}
          />
        ))}
      </ul>
    </section>
  );

  return (
    <div ref={ref} className={styles.page}>
      {back}
      <header className={styles.header}>
        <h1>{restaurant.name}</h1>
        <p>
          {restaurant.cuisine} · {restaurant.city} · {PRICE_BANDS[restaurant.price_band]}
        </p>
        <p className={styles.facts}>
          <span className={styles.badge} data-open={restaurant.is_open}>
            {restaurant.is_open ? 'Open now' : 'Closed now'}
          </span>
          <Rating value={restaurant.rating} />
          <span className={styles.hours}>
            <Clock aria-hidden size={18} /> Hours {opens} to {closes}
          </span>
        </p>
        {offer && restaurant.is_open && !elsewhere && <OfferRibbon offer={offer} detail />}
      </header>

      {!restaurant.is_open && <Notice tone="warn">This kitchen is closed, so you can’t order from it right now.</Notice>}
      {elsewhere && (
        <Notice tone="warn">
          This restaurant is in {restaurant.city}, too far to deliver to {city}.
        </Notice>
      )}
      {hidden > 0 && (
        <Notice tone="success" icon={<ShieldCheck aria-hidden size={24} />}>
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
          {picked.length > 0 && section(searched.length ? 'You were looking for' : season.dishesTitle, picked)}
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
  );
}
