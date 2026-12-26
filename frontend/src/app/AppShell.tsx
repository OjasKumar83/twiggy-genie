import { House, ReceiptText, ShoppingBag, Sparkle, UserRound } from 'lucide-react';
import { useEffect, useRef } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router';
import { Wordmark } from '../components/Wordmark';
import { CartBar } from '../features/cart/CartBar';
import { CartProvider, useCartActions } from '../features/cart/CartProvider';
import { itemCount, useCart } from '../features/cart/useCart';
import { ChatProvider } from '../features/chat/ChatProvider';
import { cx } from '../lib/cx';
import { rupees } from '../lib/format';
import { PATHS } from '../lib/paths';
import styles from './AppShell.module.css';

const LINKS = [
  { to: PATHS.home, label: 'Home', Icon: House },
  { to: PATHS.genie, label: 'Genie', Icon: Sparkle },
  { to: PATHS.orders, label: 'Orders', Icon: ReceiptText },
  { to: PATHS.profile, label: 'Profile', Icon: UserRound },
];

function Nav({ className }: { className: string | undefined }) {
  return (
    <nav className={className} aria-label="Main">
      {LINKS.map(({ to, label, Icon }) => (
        <NavLink key={to} to={to} end={to === PATHS.home} className={styles.link}>
          <Icon aria-hidden size={24} />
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
    <button type="button" className={cx(styles.cart, count > 0 && styles.cartFull)} onClick={openCart}>
      <ShoppingBag aria-hidden size={24} />
      <span>{count ? `Cart · ${count} · ${rupees(data?.total ?? 0)}` : 'Cart'}</span>
    </button>
  );
}

export function AppShell() {
  const { pathname } = useLocation();
  const main = useRef<HTMLElement>(null);
  const previous = useRef(pathname);
  const isChat = pathname === PATHS.genie;

  // Screen readers and keyboards start at the top of the new screen.
  useEffect(() => {
    if (previous.current !== pathname) main.current?.focus({ preventScroll: true });
    previous.current = pathname;
  }, [pathname]);

  return (
    <CartProvider>
      <ChatProvider>
        <a className="skip-link" href="#main">
          Skip to content
        </a>
        <div className={cx(styles.shell, isChat && styles.fixed)}>
          <header className={styles.header}>
            <div className={styles.headerInner}>
              <Link to={PATHS.home} aria-label="Twiggy home" className={styles.brand}>
                <Wordmark />
              </Link>
              <Nav className={styles.topNav} />
              <div className={styles.headerCart}>
                <HeaderCart />
              </div>
            </div>
          </header>
          <main id="main" ref={main} tabIndex={-1} className={styles.main}>
            <Outlet />
          </main>
          <div className={styles.dock}>
            {!isChat && (
              <div className={styles.cartBar}>
                <CartBar />
              </div>
            )}
            <Nav className={styles.tabs} />
          </div>
        </div>
      </ChatProvider>
    </CartProvider>
  );
}
