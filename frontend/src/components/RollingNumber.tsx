import styles from './RollingNumber.module.css';

/** A number, or an amount already written out, whose digits roll to their new place. */
export function RollingNumber({ value }: { value: number | string }) {
  const letters = Array.from(String(value));
  return (
    <span className={styles.number}>
      <span className="visually-hidden">{value}</span>
      <span aria-hidden className={styles.reels}>
        {letters.map((letter, index) => {
          // Counted from the right, so the units stay the units when a digit is added.
          const place = letters.length - index;
          return /\d/.test(letter) ? (
            <span key={place} className={styles.reel}>
              {/* Holds the width of the digit shown, so a 1 is as narrow as it should be. */}
              <i>{letter}</i>
              <span style={{ transform: `translateY(${-10 * Number(letter)}%)` }}>
                {Array.from({ length: 10 }, (_, digit) => (
                  <span key={digit}>{digit}</span>
                ))}
              </span>
            </span>
          ) : (
            <span key={`${place}${letter}`}>{letter}</span>
          );
        })}
      </span>
    </span>
  );
}
