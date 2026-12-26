import { type PointerEvent, type ReactNode, useEffect, useRef } from 'react';
import { cx } from '../lib/cx';
import { photoColor } from '../lib/photoColor';
import styles from './Ambient.module.css';

const FRAME = '[data-photos]';

/** Points the light at a group of photos, in the colour of one of them. False while that photo is still loading. */
function light(room: HTMLElement, frame: Element, photo: HTMLImageElement | null, x?: number): boolean {
  const color = photo && photoColor(photo);
  if (!color) return false;
  const around = room.getBoundingClientRect();
  const at = frame.getBoundingClientRect();
  room.style.setProperty('--glow', color);
  room.style.setProperty('--light-x', `${(x ?? at.left + at.width / 2) - around.left}px`);
  room.style.setProperty('--light-y', `${at.bottom - around.top}px`);
  return true;
}

/**
 * Lights the page behind a list from the photo being looked at, as Ambient Mode does behind a video.
 * With a mouse that is the photo under it; on a touch screen, the card in the middle of the screen.
 * Mark each card's group of photos with data-photos.
 */
export function Ambient({ children, className }: { children: ReactNode; className?: string }) {
  const root = useRef<HTMLDivElement>(null);

  const follow = (event: PointerEvent<HTMLElement>) => {
    if (event.pointerType !== 'mouse') return;
    const target = event.target as Element;
    const frame = target.closest(FRAME) ?? target.closest('a')?.querySelector(FRAME);
    if (!frame) return;
    const photo = target.closest('[data-photo]') ?? frame;
    const room = event.currentTarget;
    if (light(room, frame, photo.querySelector('img'), event.clientX)) room.dataset.lit = '';
  };

  // Without a mouse, whichever card crosses the middle of the screen lights the page.
  useEffect(() => {
    const room = root.current;
    if (!room || window.matchMedia('(hover: hover)').matches) return;
    const middle = new IntersectionObserver(
      (entries) => {
        const frame = entries.find((entry) => entry.isIntersecting)?.target;
        if (frame && light(room, frame, frame.querySelector('img'))) room.dataset.lit = '';
      },
      { rootMargin: '-45% 0px -45% 0px' },
    );
    room.querySelectorAll(FRAME).forEach((frame) => middle.observe(frame));
    return () => middle.disconnect();
  }, [children]);

  return (
    <div
      ref={root}
      className={cx(styles.room, className)}
      onPointerMove={follow}
      onPointerLeave={(event) => {
        if (event.pointerType === 'mouse') delete event.currentTarget.dataset.lit;
      }}
      // Before anyone points at anything, the first photo to arrive gives a low light.
      onLoadCapture={(event) => {
        const photo = event.target as HTMLImageElement;
        const frame = photo.closest(FRAME);
        const room = event.currentTarget;
        if (frame && !room.style.getPropertyValue('--glow')) light(room, frame, photo);
      }}
    >
      <span aria-hidden className={styles.wash} />
      <span aria-hidden className={styles.pool} />
      {children}
    </div>
  );
}
