import { Check, X } from 'lucide-react';
import type { OrderStatus } from '../../api/types';
import { Plate } from '../../components/Plate';
import styles from './Orders.module.css';
import { STATUS, STEPS } from './status';

/** The dish itself, with a ring round it that closes as the food gets nearer. */
export function PlateProgress({ name, status }: { name: string; status: OrderStatus }) {
  const cancelled = status === 'CANCELLED';
  const delivered = status === 'DELIVERED';
  const part = cancelled ? 0 : (STEPS.indexOf(status) + 1) / STEPS.length;
  const { Icon } = STATUS[status];
  const Mark = delivered ? Check : cancelled ? X : Icon;
  return (
    <div className={styles.progress} data-status={status} aria-hidden>
      <svg viewBox="0 0 200 200">
        <circle cx="100" cy="100" r="96" />
        <circle cx="100" cy="100" r="96" pathLength="100" strokeDasharray={`${part * 100} 100`} />
      </svg>
      <Plate name={name} className={styles.dish} />
      <span key={status} className={styles.mark}>
        <Mark size={28} strokeWidth={2.5} />
      </span>
    </div>
  );
}
