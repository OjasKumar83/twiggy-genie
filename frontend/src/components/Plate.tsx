import { cx } from '../lib/cx';
import { hasPlate, plateImage } from '../lib/plates';
import { DishImage } from './DishImage';
import styles from './Plate.module.css';

/** An empty plate: nothing chosen yet, or food still on its way. */
export const EmptyPlate = ({ className }: { className?: string }) => <i className={cx(styles.bare, className)} aria-hidden />;

/** A dish on a round plate, seen from above. Dishes without a cut-out are served in a plain one. */
export function Plate({ name, className }: { name: string; className?: string }) {
  return (
    <span className={cx(styles.plate, className)} aria-hidden>
      {hasPlate(name) ? (
        <img src={plateImage(name)} alt="" />
      ) : (
        <span className={styles.plain}>
          <DishImage name={name} />
        </span>
      )}
    </span>
  );
}
