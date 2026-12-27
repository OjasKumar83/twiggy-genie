import { type RefObject, useLayoutEffect, useRef } from 'react';
import { MOTION_OK } from './motion';

const EASE_OUT = 'cubic-bezier(0.16, 1, 0.3, 1)';

const itemsIn = (scope: RefObject<HTMLElement | null>) => [...(scope.current?.querySelectorAll<HTMLElement>('[data-reflow]') ?? [])];

/**
 * When a list is filtered, what stays glides to its new place and what is new fades in.
 * Give each item its own data-reflow value, and call the returned function just before the change.
 */
export function useReflow(scope: RefObject<HTMLElement | null>) {
  const before = useRef<Map<string, DOMRect> | null>(null);

  useLayoutEffect(() => {
    const was = before.current;
    before.current = null;
    if (!was) return;
    const items = itemsIn(scope);
    // Anything still gliding stops first, so every measurement is of the item's real place.
    items.forEach((item) => item.getAnimations().forEach((glide) => glide.cancel()));
    const places = items.map((item) => item.getBoundingClientRect());
    items.forEach((item, index) => {
      const from = was.get(item.dataset.reflow!);
      const to = places[index]!;
      if (!from) item.animate({ opacity: [0, 1], scale: [0.94, 1] }, { duration: 350, easing: EASE_OUT });
      else if (from.x !== to.x || from.y !== to.y) {
        item.animate({ translate: [`${from.x - to.x}px ${from.y - to.y}px`, '0px 0px'] }, { duration: 500, easing: EASE_OUT });
      }
    });
  });

  return () => {
    if (!window.matchMedia(MOTION_OK).matches) return;
    before.current = new Map(itemsIn(scope).map((item) => [item.dataset.reflow!, item.getBoundingClientRect()]));
  };
}
