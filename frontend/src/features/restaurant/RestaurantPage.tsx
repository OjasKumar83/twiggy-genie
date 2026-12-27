import { ArrowLeft, Clock } from 'lucide-react';
import { useParams, useSearchParams } from 'react-router';
import { AddControl } from '../../components/AddControl';
import { LinkButton } from '../../components/Button';
import { Rating } from '../../components/Facts';
import { Plate } from '../../components/Plate';
import { ErrorState, Loading, Notice } from '../../components/States';
import { PRICE_BANDS } from '../../lib/labels';
import { PATHS } from '../../lib/paths';
import { bestPlate, DEFAULT_TONE, toneFor } from '../../lib/plates';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useMediaQuery } from '../../lib/useMediaQuery';
import { useUser } from '../auth/useSession';
import { CartPanel } from '../cart/CartPanel';
import { useCart } from '../cart/useCart';
import { StartGroupButton } from '../groups/StartGroupButton';
import { OfferRibbon } from '../offers/OfferRibbon';
import { useOffers } from '../offers/useOffers';
import { Backdrop } from '../room/Backdrop';
import { Stage } from '../table/Stage';
import type { MenuBasket } from './DishGroupCard';
import { arrangeMenu } from './groupDishes';
import { Menu, MenuNotes } from './Menu';
import styles from './Restaurant.module.css';
import { useMenu } from './useMenu';

export function RestaurantPage() {
  const { restaurantId = '' } = useParams();
  const [params] = useSearchParams();
  const { city } = useUser();
  const wide = useMediaQuery('(min-width: 68rem)');
  const menu = useMenu(restaurantId);
  const { data: cart } = useCart();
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

  const { restaurant, dishes } = menu.data;
  const searched = params.getAll('dish');
  const [opens, closes] = restaurant.open_hours.split('-');
  const elsewhere = restaurant.city !== city;
  const canOrder = restaurant.is_open && !elsewhere;
  const offer = offers?.get(restaurant.restaurant_id);
  const basket: MenuBasket = {
    quantityOf: (dishId) => cart?.items.find((line) => line.dish_id === dishId)?.quantity ?? 0,
    control: (dish) => <AddControl key={dish.dish_id} dish={dish} disabled={!canOrder} />,
  };

  // The plate in the banner is a dish that was searched for, or the first with a cut-out.
  const { picked, rest } = arrangeMenu(dishes, searched);
  const star = bestPlate([...picked, ...rest].map((group) => group.name));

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
            {canOrder && <StartGroupButton stage restaurantId={restaurant.restaurant_id} />}
          </div>
          {star && <Plate name={star} className={styles.star} />}
        </div>
      </Stage>

      <div className={`wrap ${styles.page}`}>
        <Backdrop />
        {!restaurant.is_open && <Notice tone="warn">This kitchen is closed, so you can’t order from it right now.</Notice>}
        {elsewhere && (
          <Notice tone="warn">
            This restaurant is in {restaurant.city}, too far to deliver to {city}.
          </Notice>
        )}
        <MenuNotes menu={menu.data} />

        <div className={styles.columns}>
          <Menu menu={menu.data} searched={searched} basket={basket} />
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
