import type { VegType } from '../api/types';
import { VEG_LABELS } from '../lib/labels';
import styles from './VegMark.module.css';

/** The food mark used on Indian packaging. The word is always there, if only for screen readers. */
export function VegMark({ type, small }: { type: VegType; small?: boolean }) {
  return (
    <span className={styles.mark} data-type={type} title={small ? VEG_LABELS[type] : undefined}>
      <svg width="16" height="16" viewBox="0 0 18 18" aria-hidden>
        <rect x="1" y="1" width="16" height="16" rx="4" fill="#fff" stroke="currentColor" strokeWidth="2" />
        {type === 'nonveg' ? (
          <path d="M9 4.5 13.5 13h-9Z" fill="currentColor" />
        ) : (
          <circle cx="9" cy="9" r="4" fill="currentColor" />
        )}
      </svg>
      <span className={small ? 'visually-hidden' : undefined}>{VEG_LABELS[type]}</span>
    </span>
  );
}
