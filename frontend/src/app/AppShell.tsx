import { House, MapPin, ReceiptText, Search, ShoppingBag, UserRound } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, matchPath, NavLink, Outlet, useLocation } from 'react-router';
import { RollingNumber } from '../components/RollingNumber';
import { Sprig } from '../components/Sprig';
import { Wordmark } from '../components/Wordmark';
import { AskProvider, useAsk } from '../features/ask/AskProvider';
import { useUser } from '../features/auth/useSession';
import { CartProvider, useCartActions } from '../features/cart/CartProvider';
import { itemCount, useCart } from '../features/cart/useCart';
import { ChatProvider } from '../features/chat/ChatProvider';
import { LivePill } from '../features/live/LivePill';
import { Backdrop } from '../features/room/Backdrop';
import { ThemeButton } from '../features/room/ThemeButton';
import { cx } from '../lib/cx';
import { rupees } from '../lib/format';
import { PATHS } from '../lib/paths';
import styles from './AppShell.module.css';

const LINKS = [
  { to: PATHS.home, label: 'Home', Icon: House },
  { to: PATHS.genie, label: 'Genie', Icon: Sprig },
  { to: PATHS.orders, label: 'Orders', Icon: ReceiptText },
  { to: PATHS.profile, label: 'Profile', Icon: UserRound },
];

/** Screens that begin with a coloured stage behind the top bar and lay out their own width. */
const STAGED = [PATHS.home, PATHS.restaurant, PATHS.order, PATHS.group];

function Nav({ className }: { className: string | undefined }) {
  const { pathname } = useLocation();
  const at = LINKS.findIndex(({ to }) => (to === PATHS.home ? pathname === to : pathname.startsWith(to)));
  return (
    <nav className={className} aria-label="Main" style={{ '--at': at } as React.CSSProperties} data-none={at < 0 || undefined}>
      {LINKS.map(({ to, label, Icon }) => (
        <NavLink key={to} to={to} end={to === PATHS.home} className={styles.link} viewTransition>
          <Icon aria-hidden size={22} />
          <span>{label}</span>
        </NavLink>
      ))}
    </nav>
  );
}

function HeaderCart() {
  const { data } = useCart();
  const { openCart } = useCartActions();
  const count = itemCount(data);
  return (
    <button type="button" className={cx(styles.cart, count > 0 && styles.cartFull)} onClick={openCart} data-cart-target>
      <ShoppingBag aria-hidden size={20} />
      <span className="visually-hidden">Cart{count > 0 && `, ${count} in it`}</span>
      {count > 0 ? <RollingNumber value={rupees(data?.total ?? 0)} /> : <span aria-hidden>Cart</span>}
      {count > 0 && (
        <b key={count} aria-hidden>
          {count}
        </b>
      )}
    </button>
  );
}

function Header({ staged }: { staged: boolean }) {
  const { city } = useUser();
  const ask = useAsk();
  const { pathname } = useLocation();
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const look = () => setScrolled(window.scrollY > 40);
    look();
    window.addEventListener('scroll', look, { passive: true });
    return () => window.removeEventListener('scroll', look);
  }, [pathname]);

  return (
    <header className={cx(styles.header, staged && styles.staged)} data-scrolled={scrolled || undefined}>
      <div className={cx('wrap', styles.headerInner)}>
        <Link to={PATHS.home} aria-label="Twiggy home" className={styles.brand} viewTransition>
          <Wordmark />
        </Link>
        <Link to={PATHS.profile} className={styles.city} aria-label={`Delivering in ${city}. Change it in your profile`}>
          <MapPin aria-hidden size={18} /> {city}
        </Link>
        <button type="button" className={styles.ask} onClick={ask}>
          <Search aria-hidden size={20} />
          <span>Ask Genie or search</span>
          <kbd aria-hidden>Ctrl K</kbd>
        </button>
        <Nav className={styles.topNav} />
        <div className={styles.look}>
          <ThemeButton />
        </div>
        <div className={styles.headerCart}>
          <HeaderCart />
        </div>
      </div>
    </header>
  );
}

export function AppShell() {
  const { pathname } = useLocation();
  const main = useRef<HTMLElement>(null);
  const previous = useRef(pathname);
  const isChat = pathname === PATHS.genie;
  const staged = STAGED.some((path) => matchPath(path, pathname));

  // Screen readers and keyboards start at the top of the new screen.
  useEffect(() => {
    if (previous.current !== pathname) main.current?.focus({ preventScroll: true });
    previous.current = pathname;
  }, [pathname]);

  return (
    <CartProvider>
      <ChatProvider>
        <AskProvider>
          <a className="skip-link" href="#main">
            Skip to content
          </a>
          <div className={cx(styles.shell, isChat && styles.fixed)}>
            {!staged && <Backdrop />}
            <Header staged={staged} />
            <main id="main" ref={main} tabIndex={-1} className={cx(styles.main, !staged && 'wrap', !staged && styles.plain)}>
              <Outlet />
            </main>
            <div className={styles.dock}>
              {!isChat && <LivePill />}
              <Nav className={styles.tabs} />
            </div>
          </div>
        </AskProvider>
      </ChatProvider>
    </CartProvider>
  );
}
