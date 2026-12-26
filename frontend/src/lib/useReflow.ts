import { Flip } from 'gsap/Flip';
import { type RefObject, useLayoutEffect, useRef } from 'react';
import { gsap, MOTION_OK } from './motion';

gsap.registerPlugin(Flip);

/**
 * When a list is filtered, what stays glides to its new place and what is new fades in.
 * Call the returned function just before the change.
 */
export function useReflow(scope: RefObject<HTMLElement | null>) {
  const before = useRef<ReturnType<typeof Flip.getState> | null>(null);

  useLayoutEffect(() => {
    const state = before.current;
    before.current = null;
    if (!state || !scope.current) return;
    const items = scope.current.querySelectorAll('[data-flip-id]');
    Flip.from(state, {
      targets: items,
      duration: 0.5,
      ease: 'power3.out',
      onEnter: (fresh) => gsap.fromTo(fresh, { opacity: 0, scale: 0.94 }, { opacity: 1, scale: 1, duration: 0.35, clearProps: 'opacity,transform' }),
    });
  });

  return () => {
    const items = scope.current?.querySelectorAll('[data-flip-id]');
    if (!items?.length || !window.matchMedia(MOTION_OK).matches) return;
    Flip.killFlipsOf(items, true);
    before.current = Flip.getState(items);
  };
}
