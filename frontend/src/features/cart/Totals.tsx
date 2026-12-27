import { useState } from 'react';
import type { CartOffer } from '../../api/types';
import { RollingNumber } from '../../components/RollingNumber';
import { Notice } from '../../components/States';
import { rupees } from '../../lib/format';
import { friendlyError } from '../../lib/messages';
import { CartOfferBox } from '../offers/CartOfferBox';
import styles from './Cart.module.css';

interface Props {
  bill: { subtotal: number; discount: number; total: number };
  /** Leave out for people who cannot change it. */
  offer?: CartOffer | null;
  updating?: boolean;
  busy?: boolean;
  error?: Error | null;
  /** Calls `done` with the new total once the server has agreed. */
  onOffer?: (apply: boolean, done: (total: number) => void) => void;
}

/** The offer, then what there is to pay. */
export function Totals({ bill, offer, updating = false, busy = false, error, onOffer }: Props) {
  /** The total after pressing "Save", while that press is being celebrated. */
  const [applied, setApplied] = useState<number | null>(null);
  const celebrate = applied === bill.total; // over once the food changes
  const off = bill.discount > 0;

  return (
    <>
      {offer && onOffer && (
        <CartOfferBox
          offer={offer}
          celebrate={celebrate}
          busy={busy}
          disabled={updating}
          onChange={(apply) => {
            setApplied(null);
            onOffer(apply, (total) => apply && setApplied(total));
          }}
        />
      )}
      {error && <Notice tone="error">{friendlyError(error)}</Notice>}
      {off && (
        <dl className={styles.sums}>
          <div>
            <dt>Food</dt>
            <dd>{rupees(bill.subtotal)}</dd>
          </div>
          <div className={styles.saved}>
            <dt>Offer</dt>
            <dd>−{rupees(bill.discount)}</dd>
          </div>
        </dl>
      )}
      <p className={styles.total}>
        <span>{off ? 'To pay' : 'Total'}</span>
        <RollingNumber value={rupees(bill.total)} />
      </p>
    </>
  );
}
