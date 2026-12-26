/** The brand symbol: the sprig that finishes a plate. Drawn in the current text colour. */
export const LEAF = 'M0 0C1.2-5 5-8.4 10.6-8.8 10-3.2 6.2.4 0 0Z';

export function Sprig({ size = 24, className }: { size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden className={className}>
      <path d="M8.5 28C10.5 20 14.5 13 21 7.5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
      <g fill="currentColor">
        <path data-leaf d={LEAF} transform="translate(20 8.6) rotate(-8) scale(.92)" />
        <path data-leaf d={LEAF} transform="translate(14.8 15.2) rotate(38) scale(1.08)" />
        <path data-leaf d={LEAF} transform="translate(15.6 13.8) rotate(-72) scale(1.02)" />
        <path data-leaf d={LEAF} transform="translate(10.6 21.6) rotate(42) scale(.98)" />
        <path data-leaf d={LEAF} transform="translate(11 20.8) rotate(-74) scale(.94)" />
      </g>
    </svg>
  );
}
