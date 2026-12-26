import { Check } from 'lucide-react';
import { useRef } from 'react';
import type { OrderStatus } from '../../api/types';
import { gsap, MOTION_OK, useGSAP } from '../../lib/motion';
import { STATUS, STEPS } from './status';
import styles from './Orders.module.css';

export function StatusSteps({ status }: { status: OrderStatus }) {
  const current = STEPS.indexOf(status);
  const ref = useRef<HTMLOListElement>(null);

  useGSAP(
    () => {
      const media = gsap.matchMedia();
      media.add(MOTION_OK, () => {
        const icon = ref.current?.querySelector('[aria-current] > span');
        if (icon) gsap.fromTo(icon, { scale: 0.6 }, { scale: 1, duration: 0.6, ease: 'back.out(2.5)' });
      });
    },
    { scope: ref, dependencies: [status] },
  );

  return (
    <ol ref={ref} className={styles.steps}>
      {STEPS.map((step, index) => {
        const { short, Icon } = STATUS[step];
        const state = index < current || status === 'DELIVERED' ? 'done' : index === current ? 'now' : 'later';
        return (
          <li key={step} data-state={state} aria-current={index === current ? 'step' : undefined}>
            <span aria-hidden>{state === 'done' ? <Check size={24} strokeWidth={3} /> : <Icon size={24} />}</span>
            <p>
              {short}
              <small>{state === 'done' ? 'Done' : state === 'now' ? 'Now' : 'Next'}</small>
            </p>
          </li>
        );
      })}
    </ol>
  );
}
