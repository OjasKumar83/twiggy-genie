import type { RefObject } from 'react';
import { gsap, MOTION_OK, useGSAP } from '../../lib/motion';

/** Gentle looping motion for scene parts marked with data-anim. Off for reduced motion. */
export function useSceneMotion(scope: RefObject<Element | null>, key: string) {
  useGSAP(
    () => {
      const media = gsap.matchMedia();
      media.add(MOTION_OK, () => {
        const each = (name: string, animate: (element: Element, index: number) => void) =>
          scope.current?.querySelectorAll(`[data-anim="${name}"]`).forEach(animate);
        const loop = { repeat: -1, yoyo: true, ease: 'sine.inOut' } as const;

        each('twinkle', (el, i) => gsap.to(el, { ...loop, opacity: 0.35, duration: 0.9, delay: (i % 5) * 0.3 }));
        each('float', (el, i) => gsap.to(el, { ...loop, y: -6, duration: 2.4, delay: i * 0.4 }));
        each('sway', (el) => gsap.fromTo(el, { rotation: -4 }, { ...loop, rotation: 4, duration: 2.8, transformOrigin: '50% 0%' }));
        each('spin', (el) => gsap.to(el, { rotation: 360, duration: 60, ease: 'none', repeat: -1, transformOrigin: '50% 50%' }));
        each('rise', (el, i) =>
          gsap.fromTo(el, { y: 8, opacity: 0 }, { y: -10, opacity: 1, duration: 1.8, delay: i * 0.5, ...loop }),
        );
        each('fall', (el, i) =>
          gsap.fromTo(
            el,
            { y: -30, x: 0, opacity: 1 },
            { y: 90, x: i % 2 ? 14 : -14, opacity: 0, duration: 4 + (i % 4), delay: (i % 7) * 0.6, ease: 'none', repeat: -1 },
          ),
        );
        each('rain', (el, i) =>
          gsap.fromTo(el, { y: -20, opacity: 1 }, { y: 60, opacity: 0, duration: 0.9, delay: (i % 9) * 0.11, ease: 'none', repeat: -1 }),
        );
        each('burst', (el, i) =>
          gsap
            .timeline({ repeat: -1, delay: i * 0.9, repeatDelay: 1.4 })
            .fromTo(el, { scale: 0.2, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.8, ease: 'power3.out', transformOrigin: '50% 50%' })
            .to(el, { opacity: 0.25, scale: 1.08, duration: 1.6 }),
        );
      });
    },
    { scope, dependencies: [key], revertOnUpdate: true },
  );
}
