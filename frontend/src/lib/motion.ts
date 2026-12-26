/** Shared GSAP setup. Every animation is skipped when the visitor asks for reduced motion. */

import { useGSAP } from '@gsap/react';
import gsap from 'gsap';
import type { RefObject } from 'react';

gsap.registerPlugin(useGSAP);

export const MOTION_OK = '(prefers-reduced-motion: no-preference)';

/** Lifts elements marked data-enter into place, one after another. `ready` re-runs it once data arrives. */
export function useEnter(scope: RefObject<HTMLElement | null>, ready: unknown = true) {
  useGSAP(
    () => {
      const media = gsap.matchMedia();
      media.add(MOTION_OK, () => {
        const items = scope.current?.querySelectorAll('[data-enter]');
        if (!items?.length) return;
        gsap.fromTo(
          items,
          { y: 14, autoAlpha: 0 },
          { y: 0, autoAlpha: 1, duration: 0.45, ease: 'power2.out', stagger: 0.04, clearProps: 'all' },
        );
      });
    },
    { scope, dependencies: [ready], revertOnUpdate: true },
  );
}

export { gsap, useGSAP };
