import { Check } from 'lucide-react';
import type { OrderStatus } from '../../api/types';
import styles from './StatusSteps.module.css';
import { STATUS, STEPS } from './status';

export function StatusSteps({ status }: { status: OrderStatus }) {
  const current = STEPS.indexOf(status);
  return (
    <ol className={styles.steps}>
      {STEPS.map((step, index) => {
        const { short, Icon } = STATUS[step];
        const state = index < current || status === 'DELIVERED' ? 'done' : index === current ? 'now' : 'later';
        return (
          <li key={step} data-state={state} aria-current={index === current ? 'step' : undefined}>
            <span key={state} aria-hidden>
              {state === 'done' ? <Check size={18} strokeWidth={3} /> : <Icon size={18} />}
            </span>
            <p>
              {short}
              <span className="visually-hidden">{state === 'done' ? ': done' : state === 'now' ? ': now' : ': next'}</span>
            </p>
          </li>
        );
      })}
    </ol>
  );
}
