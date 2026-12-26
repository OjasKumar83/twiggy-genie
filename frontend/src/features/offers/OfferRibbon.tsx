import { BadgePercent } from 'lucide-react';
import type { Offer } from '../../api/types';
import { rupees } from '../../lib/format';
import styles from './Offers.module.css';

/** `detail` adds the minimum when the title does not already say it. */
export function OfferRibbon({ offer, detail = false }: { offer: Offer; detail?: boolean }) {
  const minimum = rupees(offer.min_subtotal);
  return (
    <span className={styles.ribbon}>
      <BadgePercent aria-hidden size={20} />
      <span>
        <span className="visually-hidden">Offer: </span>
        {offer.title}
        {detail && offer.min_subtotal > 0 && !offer.title.includes(minimum) && `, on food of ${minimum} or more`}
      </span>
    </span>
  );
}
