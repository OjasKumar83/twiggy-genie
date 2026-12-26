import type { VegType } from '../api/types';
import { VEG_LABELS } from '../lib/labels';
import styles from './VegMark.module.css';

/** The food mark used on Indian packaging, always with the word beside it. */
export function VegMark({ type }: { type: VegType }) {
  return (
    <span className={styles.mark} data-type={type}>
      <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden>
        <rect x="1" y="1" width="16" height="16" rx="3" fill="#fff" stroke="currentColor" strokeWidth="2" />
        {type === 'nonveg' ? (
          <path d="M9 4.5 13.5 13h-9Z" fill="currentColor" />
        ) : (
          <circle cx="9" cy="9" r="4" fill="currentColor" />
        )}
      </svg>
      {VEG_LABELS[type]}
    </span>
  );
}
