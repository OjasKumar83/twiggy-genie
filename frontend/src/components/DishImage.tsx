import { useState } from 'react';
import { cx } from '../lib/cx';
import { dishImage, smallDishImage } from '../lib/dishImage';
import styles from './DishImage.module.css';

/** Cards are at most about this wide; the browser multiplies it by the screen's sharpness to pick a file. */
const SIZES = '300px';

/** A dish photo, or a drawn plate if there is none. Decorative: the dish name is always written beside it. */
export function DishImage({ name, className }: { name: string; className?: string }) {
  const src = dishImage(name);
  const [failed, setFailed] = useState<string | null>(null);
  return (
    <span className={cx(styles.frame, className)} aria-hidden>
      {failed === src ? (
        <svg viewBox="0 0 120 90" preserveAspectRatio="xMidYMid slice" className={styles.plate}>
          <ellipse cx="60" cy="58" rx="40" ry="11" className={styles.shadow} />
          <circle cx="60" cy="45" r="29" className={styles.rim} />
          <circle cx="60" cy="45" r="20" className={styles.well} />
          <path d="M46 47a14 14 0 0 0 28 0Z" className={styles.food} />
          <path d="M54 40c-4-5 3-7 0-12M66 40c-4-5 3-7 0-12" className={styles.steam} />
          <path d="M20 26v38M16 26v10a4 4 0 0 0 8 0V26M100 26c-6 3-7 14 0 18v20" className={styles.cutlery} />
        </svg>
      ) : (
        <img src={src} srcSet={`${smallDishImage(name)} 640w, ${src} 960w`} sizes={SIZES} alt="" loading="lazy" decoding="async" onError={() => setFailed(src)} />
      )}
    </span>
  );
}
