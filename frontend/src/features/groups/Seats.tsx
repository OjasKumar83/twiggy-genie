import type { GroupPerson } from '../../api/types';
import { Plate } from '../../components/Plate';
import { Initial } from './Initial';
import styles from './Group.module.css';

/** Where people sit, in degrees from the top. Opposite each other first, and nobody moves when others join. */
const SPOTS = [0, 180, 90, 270, 45, 225, 135, 315];

interface Props {
  people: GroupPerson[];
  dish: string;
  /** Shows the empty seats too. */
  joinable?: boolean;
}

/** The table: a dish in the middle and one seat for each person. A picture of the list beside the menu. */
export function Seats({ people, dish, joinable }: Props) {
  const over = people.length - SPOTS.length;
  return (
    <div className={styles.seats} aria-hidden>
      {dish && <Plate name={dish} className={styles.dish} />}
      {SPOTS.map((spot, index) => {
        const person = people[index];
        const isLast = index === SPOTS.length - 1;
        return (
          <span key={spot} className={styles.seat} style={{ '--spot': `${spot}deg` } as React.CSSProperties}>
            {isLast && over > 0 ? (
              <span className={styles.more}>+{over + 1}</span>
            ) : person ? (
              <Initial key={person.name} name={person.name} index={index} />
            ) : (
              joinable && <i />
            )}
          </span>
        );
      })}
    </div>
  );
}
