import { type ReactNode, useLayoutEffect, useState } from 'react';
import { cx } from '../../lib/cx';
import { DEFAULT_TONE, type Tone } from '../../lib/plates';
import { room } from '../room/engine';
import styles from './Stage.module.css';

interface Props {
  tone: Tone;
  className?: string;
  children: ReactNode;
  /** Colours the whole page's top bar to match, for a stage that sits behind it. */
  underHeader?: boolean;
  'aria-labelledby'?: string;
}

/** A band in the colour of the dish in front. A new colour spreads out from the plate, like ink. */
export function Stage({ tone, className, children, underHeader, ...rest }: Props) {
  const [washes, setWashes] = useState([{ key: 0, bg: tone.bg }]);
  const newest = washes.at(-1)!;
  if (newest.bg !== tone.bg) setWashes([...washes.slice(-3), { key: newest.key + 1, bg: tone.bg }]);

  // The rest of the page is a room in the same colour.
  useLayoutEffect(() => room.tint(tone), [tone]);
  useLayoutEffect(() => () => room.tint(DEFAULT_TONE), []);

  useLayoutEffect(() => {
    if (!underHeader) return;
    const { style, dataset } = document.documentElement;
    dataset.staged = ''; // the bar only takes the stage's ink while there is a stage
    style.setProperty('--stage-bg', tone.bg);
    style.setProperty('--stage-ink', tone.ink);
    return () => {
      delete dataset.staged;
      style.setProperty('--stage-bg', DEFAULT_TONE.bg);
      style.setProperty('--stage-ink', DEFAULT_TONE.ink);
    };
  }, [tone, underHeader]);

  return (
    <section
      {...rest}
      className={cx(styles.stage, className)}
      style={{ '--stage-bg': tone.bg, '--stage-ink': tone.ink, backgroundColor: washes[0]!.bg } as React.CSSProperties}
    >
      {washes.map((wash) => (
        <span
          key={wash.key}
          aria-hidden
          className={styles.wash}
          style={{ background: wash.bg }}
          // Once it covers the stage, the colours under it can go.
          onAnimationEnd={() => setWashes((all) => all.filter((other) => other.key >= wash.key))}
        />
      ))}
      <span aria-hidden className={styles.light} />
      {children}
    </section>
  );
}
