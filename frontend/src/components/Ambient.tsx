import { type PointerEvent, type ReactNode, useEffect, useRef } from 'react';
import { room } from '../features/room/engine';
import { photoColor } from '../lib/photoColor';

const FRAME = '[data-photos]';

/** Lights the room from under a group of photos, in the colour of one of them. */
function light(list: HTMLElement, frame: Element, photo: HTMLImageElement | null, x?: number) {
  const color = photo && photoColor(photo);
  if (!color) return; // still loading
  const box = frame.getBoundingClientRect();
  room.light(frame, x ?? box.left + box.width / 2, color);
  list.style.setProperty('--glow', color);
  list.dataset.lit = '';
}

/**
 * Lights the page behind a list from the photo being looked at, as Ambient Mode does behind a video.
 * With a mouse that is the photo under it; on a touch screen, the card in the middle of the screen.
 * Mark each card's group of photos with data-photos.
 */
export function Ambient({ children }: { children: ReactNode }) {
  const root = useRef<HTMLDivElement>(null);

  const follow = (event: PointerEvent<HTMLElement>) => {
    if (event.pointerType !== 'mouse') return;
    const target = event.target as Element;
    const frame = target.closest(FRAME) ?? target.closest('a')?.querySelector(FRAME);
    if (!frame) return;
    const photo = target.closest('[data-photo]') ?? frame;
    light(event.currentTarget, frame, photo.querySelector('img'), event.clientX);
  };

  // Without a mouse, whichever card crosses the middle of the screen lights the page.
  useEffect(() => {
    const list = root.current;
    if (!list || window.matchMedia('(hover: hover)').matches) return;
    const middle = new IntersectionObserver(
      (entries) => {
        const frame = entries.find((entry) => entry.isIntersecting)?.target;
        if (frame) light(list, frame, frame.querySelector('img'));
      },
      { rootMargin: '-45% 0px -45% 0px' },
    );
    list.querySelectorAll(FRAME).forEach((frame) => middle.observe(frame));
    return () => middle.disconnect();
  }, [children]);

  useEffect(() => room.dim, []);

  return (
    <div
      ref={root}
      onPointerMove={follow}
      onPointerLeave={(event) => {
        if (event.pointerType !== 'mouse') return;
        delete event.currentTarget.dataset.lit;
        room.dim();
      }}
    >
      {children}
    </div>
  );
}
