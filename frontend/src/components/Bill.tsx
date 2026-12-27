import { Clock, MapPin } from 'lucide-react';
import type { ReactNode } from 'react';
import type { Cart } from '../api/types';
import { rupees } from '../lib/format';
import { SPICE_LABELS } from '../lib/labels';
import styles from './Bill.module.css';
import { Notice } from './States';

interface BillProps {
  cart: Cart;
  address: string;
  etaMinutes: number;
  warnings?: string[];
  children?: ReactNode;
}

/** The order, laid out like a paper bill, exactly as it will be placed. */
export function Bill({ cart, address, etaMinutes, warnings, children }: BillProps) {
  return (
    <div className={styles.bill}>
      <div className={styles.paper} data-paper>
        <p className={styles.from}>Your bill from</p>
        <p className={styles.name}>{cart.restaurant_name}</p>
        <ul className={styles.lines}>
          {cart.items.map((line) => (
            <li key={line.dish_id}>
              <span>
                <strong>{line.quantity} ×</strong> {line.name}
                {line.spice_level != null && <span className={styles.spice}>{SPICE_LABELS[line.spice_level]}</span>}
              </span>
              <span>{rupees(line.line_total)}</span>
            </li>
          ))}
        </ul>
        {cart.discount > 0 && (
          <dl className={styles.sums}>
            <div>
              <dt>Food</dt>
              <dd>{rupees(cart.subtotal)}</dd>
            </div>
            <div className={styles.saved}>
              <dt>Offer</dt>
              <dd>−{rupees(cart.discount)}</dd>
            </div>
          </dl>
        )}
        <p className={styles.total}>
          <span>{cart.discount > 0 ? 'To pay' : 'Total to pay'}</span>
          <span>{rupees(cart.total)}</span>
        </p>
        <p className={styles.small}>No delivery fee or tax added.</p>
        <dl className={styles.delivery}>
          <div>
            <dt>
              <MapPin aria-hidden size={20} /> Deliver to
            </dt>
            <dd>{address}</dd>
          </div>
          <div>
            <dt>
              <Clock aria-hidden size={20} /> Arrives in
            </dt>
            <dd>about {etaMinutes} minutes</dd>
          </div>
        </dl>
      </div>
      {warnings && warnings.length > 0 && (
        <Notice tone="warn">
          {warnings.map((warning) => (
            <p key={warning}>{warning}</p>
          ))}
        </Notice>
      )}
      {children}
    </div>
  );
}
