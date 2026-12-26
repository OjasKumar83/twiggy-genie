import { useGSAP } from '@gsap/react';
import gsap from 'gsap';
import { useRef } from 'react';
import { rupees } from '../lib/format';
import { MOTION_OK } from '../lib/motion';

/** A price that rolls down from `from` once. Both ends are amounts the server sent. */
export function RollingPrice({ value, from }: { value: number; from: number | null }) {
  const ref = useRef<HTMLSpanElement>(null);

  useGSAP(
    () => {
      // Writes into React's own text node, so later updates still land.
      const text = ref.current?.firstChild;
      if (!text || from === null || from <= value) return;
      const media = gsap.matchMedia();
      media.add(MOTION_OK, () => {
        const price = { now: from };
        const show = () => {
          text.nodeValue = rupees(Math.round(price.now));
        };
        show();
        gsap.to(price, { now: value, duration: 0.7, ease: 'power2.out', onUpdate: show });
        return () => {
          text.nodeValue = rupees(value);
        };
      });
    },
    { dependencies: [value, from], revertOnUpdate: true },
  );

  return <span ref={ref}>{rupees(value)}</span>;
}
