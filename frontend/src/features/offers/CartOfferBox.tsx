import { BadgePercent, X } from 'lucide-react';
import type { CartOffer } from '../../api/types';
import { Button } from '../../components/Button';
import { rupees } from '../../lib/format';
import { offerState } from './offerState';
import styles from './Offers.module.css';

interface Props {
  offer: CartOffer;
  /** True just after the person pressed the button, so the saving lands once. */
  celebrate: boolean;
  busy: boolean;
  disabled: boolean;
  onChange: (apply: boolean) => void;
}

export function CartOfferBox({ offer, celebrate, busy, disabled, onChange }: Props) {
  const state = offerState(offer);

  const applied = state === 'saving' || state === 'waiting';

  return (
    <div className={styles.box} data-state={state}>
      <p className={styles.title}>
        <BadgePercent aria-hidden size={22} />
        <span>{offer.title}</span>
      </p>
      {(state === 'short' || state === 'waiting') && (
        <>
          <p>Add {rupees(offer.add_more)} more to use this offer.</p>
          <div className={styles.meter} aria-hidden>
            <span style={{ width: `${100 - (offer.add_more / Math.max(offer.min_subtotal, 1)) * 100}%` }} />
          </div>
        </>
      )}
      {state === 'ready' && (
        <Button wide busy={busy} disabled={disabled} onClick={() => onChange(true)}>
          Save {rupees(offer.saving)}
        </Button>
      )}
      {applied && (
        <div className={styles.row}>
          {state === 'saving' && (
            <p className={styles.stamp} data-new={celebrate || undefined} role="status">
              You save {rupees(offer.saving)}
            </p>
          )}
          <Button variant="quiet" busy={busy} disabled={disabled} onClick={() => onChange(false)} icon={<X aria-hidden size={18} />}>
            Remove offer
          </Button>
        </div>
      )}
    </div>
  );
}
