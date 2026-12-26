import styles from './Wordmark.module.css';

export function Wordmark() {
  return (
    <span className={styles.wordmark}>
      twiggy<span aria-hidden>.</span>
    </span>
  );
}
