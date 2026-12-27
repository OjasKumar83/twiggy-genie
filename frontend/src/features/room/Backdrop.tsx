import { useEffect, useLayoutEffect, useRef } from 'react';
import { DEFAULT_TONE, toneFor } from '../../lib/plates';
import { room } from './engine';
import styles from './Backdrop.module.css';

/** The moving background. Put it first inside the part of the page it should fill. */
export function Backdrop() {
  const view = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => room.mount(view.current!), []);
  return (
    <div className={styles.floor} aria-hidden>
      <div ref={view} className={styles.view} />
    </div>
  );
}

/** Gives the room the colour of a dish while this is on screen. */
export function useRoomOf(dish: string | undefined) {
  useEffect(() => {
    if (!dish) return;
    room.tint(toneFor(dish));
    return () => room.tint(DEFAULT_TONE);
  }, [dish]);
}
