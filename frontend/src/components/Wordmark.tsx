import { LEAF } from './Sprig';
import styles from './Wordmark.module.css';

/** The dot on the i is a leaf. */
export function Wordmark() {
  return (
    <span className={styles.wordmark} aria-hidden>
      tw
      <span>
        ı
        <svg viewBox="0 -9 11 9.4">
          <path d={LEAF} fill="currentColor" />
        </svg>
      </span>
      ggy
    </span>
  );
}
