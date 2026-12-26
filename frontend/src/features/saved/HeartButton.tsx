import { useGSAP } from '@gsap/react';
import gsap from 'gsap';
import { Heart } from 'lucide-react';
import { useRef } from 'react';
import type { Dish, Restaurant, SavedDish } from '../../api/types';
import { cx } from '../../lib/cx';
import { MOTION_OK } from '../../lib/motion';
import styles from './Saved.module.css';
import { useHeart } from './useSaved';

/** A dish as the saved list keeps it. */
export const asSaved = (
  dish: Dish,
  restaurant: Pick<Restaurant, 'restaurant_id' | 'name' | 'is_open'>,
): SavedDish => ({
  ...dish,
  restaurant_id: restaurant.restaurant_id,
  restaurant_name: restaurant.name,
  is_open: restaurant.is_open,
});

export function HeartButton({ item, className }: { item: SavedDish; className?: string }) {
  const { saved, toggle } = useHeart(item);
  const icon = useRef<HTMLSpanElement>(null);
  const { contextSafe } = useGSAP();

  const pop = contextSafe(() => {
    if (saved || !window.matchMedia(MOTION_OK).matches) return;
    gsap.fromTo(icon.current, { scale: 0.5 }, { scale: 1, duration: 0.6, ease: 'elastic.out(1.2, 0.4)' });
  });

  return (
    <button
      type="button"
      className={cx(styles.heart, className)}
      aria-pressed={saved}
      aria-label={`${saved ? 'Saved' : 'Save'} ${item.name}`}
      onClick={() => {
        pop();
        toggle();
      }}
    >
      <span ref={icon} className={styles.icon}>
        <Heart aria-hidden size={22} fill={saved ? 'currentColor' : 'none'} />
      </span>
      {saved ? 'Saved' : 'Save'}
    </button>
  );
}
