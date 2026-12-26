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

  const pop = () => {
    if (saved || !window.matchMedia(MOTION_OK).matches) return;
    icon.current?.animate({ scale: [0.5, 1.25, 0.92, 1] }, { duration: 450, easing: 'ease-out' });
  };

  return (
    <button
      type="button"
      className={cx(styles.heart, className)}
      aria-pressed={saved}
      aria-label={`Save ${item.name}`}
      onClick={() => {
        pop();
        toggle();
      }}
    >
      <span ref={icon} className={styles.icon}>
        <Heart aria-hidden size={20} strokeWidth={2.25} fill={saved ? 'currentColor' : 'none'} />
      </span>
    </button>
  );
}
