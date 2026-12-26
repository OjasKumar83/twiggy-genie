import { useGSAP } from '@gsap/react';
import gsap from 'gsap';
import { BadgePercent, X } from 'lucide-react';
import { useRef } from 'react';
import type { CartOffer } from '../../api/types';
import { Button } from '../../components/Button';
import { rupees } from '../../lib/format';
import { MOTION_OK } from '../../lib/motion';
import { offerState } from './offerState';
import styles from './Offers.module.css';

interface Props {
  offer: CartOffer;
  /** True just after the person pressed the button, so the stamp lands once. */
  celebrate: boolean;
  busy: boolean;
  disabled: boolean;
  onChange: (apply: boolean) => void;
}

export function CartOfferBox({ offer, celebrate, busy, disabled, onChange }: Props) {
  const stamp = useRef<HTMLParagraphElement>(null);
  const state = offerState(offer);

  useGSAP(
    () => {
      const media = gsap.matchMedia();
      media.add(MOTION_OK, () => {
        if (!celebrate || !stamp.current) return;
        gsap.fromTo(
          stamp.current,
          { scale: 1.9, rotation: -16, autoAlpha: 0 },
          { scale: 1, rotation: -3, autoAlpha: 1, duration: 0.45, delay: 0.3, ease: 'back.out(2)' },
        );
      });
    },
    { dependencies: [celebrate, state] },
  );

  const applied = state === 'saving' || state === 'waiting';

  return (
    <div className={styles.box} data-state={state}>
      <p className={styles.title}>
        <BadgePercent aria-hidden size={22} />
        <span>{offer.title}</span>
      </p>
      {state === 'saving' && (
        <p ref={stamp} className={styles.stamp} role="status">
          You save {rupees(offer.saving)}
        </p>
      )}
      {(state === 'short' || state === 'waiting') && <p>Add {rupees(offer.add_more)} more to use this offer.</p>}
      {state === 'ready' && (
        <Button wide large className={styles.save} busy={busy} disabled={disabled} onClick={() => onChange(true)}>
          Save {rupees(offer.saving)}
        </Button>
      )}
      {applied && (
        <Button
          variant="quiet"
          busy={busy}
          disabled={disabled}
          onClick={() => onChange(false)}
          icon={<X aria-hidden size={20} />}
        >
          Remove offer
        </Button>
      )}
    </div>
  );
}
