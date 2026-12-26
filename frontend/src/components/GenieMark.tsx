import styles from './GenieMark.module.css';
import { Sprig } from './Sprig';

/** Genie's face: the sprig on a round plate. Its leaves stir while Genie is working. */
export function GenieMark({ size = 40, busy }: { size?: number; busy?: boolean }) {
  return (
    <span className={styles.mark} style={{ width: size, height: size }} data-busy={busy || undefined} aria-hidden>
      <Sprig size={size * 0.62} />
    </span>
  );
}
