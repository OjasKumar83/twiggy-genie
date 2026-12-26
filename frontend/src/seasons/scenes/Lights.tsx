/** Holiday: pine trees, a gift and a warm sweet under a string of lights. */

import { LeftGround, scatter, Steam } from './parts';

const Tree = ({ x, y, s }: { x: number; y: number; s: number }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <rect x="-7" y="96" width="14" height="22" rx="3" fill="#7A4A26" />
    <path d="M0 0 34 42H18l28 34H26l32 34H-58l32-34h-20l28-34h-16Z" fill="var(--deco3)" />
    <path d="M0 0 14 18c-9 3-19 3-28 0Z" fill="var(--hero-ink)" />
    {[
      [-12, 40],
      [14, 62],
      [-22, 88],
      [20, 98],
    ].map(([cx, cy]) => (
      <circle key={cy} data-anim="twinkle" cx={cx} cy={cy} r="5" fill="var(--deco1)" />
    ))}
  </g>
);

export function LightsScene() {
  return (
    <>
      <g fill="var(--hero-ink)">
        {scatter(22, 390, 200).map(({ x, y, i }) => (
          <circle key={i} data-anim="fall" cx={x} cy={y} r={i % 3 ? 2.2 : 3.4} opacity="0.85" />
        ))}
      </g>
      <Tree x={296} y={96} s={1.55} />
      <Tree x={358} y={192} s={0.7} />
      <Tree x={206} y={176} s={0.82} />
      <LeftGround y={297} fill="var(--hero-ink)" />
      <path d="M-4 320c20-36 90-48 170-36s130-34 186-16c40 14 90 14 160 4s190-6 308 0v48Z" fill="var(--hero-ink)" />
      <path
        data-anim="float"
        d="m298 66 7 15 16 2-12 11 3 16-14-8-14 8 3-16-12-11 16-2Z"
        fill="var(--deco1)"
      />
      <g>
        <rect x="30" y="232" width="74" height="62" rx="6" fill="var(--deco2)" />
        <rect x="24" y="220" width="86" height="20" rx="5" fill="var(--deco2)" />
        <path d="M60 220h16v74H60Z" fill="var(--deco1)" />
        <path d="M68 220c-30-4-28-30-8-22 5 3 8 12 8 22Zm0 0c30-4 28-30 8-22-5 3-8 12-8 22Z" fill="var(--deco1)" />
      </g>
      <Steam x={144} y={232} />
      <g>
        <ellipse cx="170" cy="292" rx="70" ry="10" fill="#000" opacity="0.14" />
        <circle cx="148" cy="262" r="21" fill="#8A3B12" />
        <circle cx="190" cy="262" r="21" fill="#8A3B12" />
        <circle cx="169" cy="244" r="21" fill="#9C4416" />
        <path d="M107 268h124c-5 20-22 28-62 28s-57-8-62-28Z" fill="#fff" />
        <path d="M112 275h114" stroke="var(--deco2)" strokeWidth="5" />
      </g>
    </>
  );
}

/** A string of bulbs across the top of the panel. */
export function LightsOverlay() {
  const colors = ['var(--deco1)', 'var(--deco2)', 'var(--hero-ink)', 'var(--deco3)'];
  return (
    <svg viewBox="0 0 1200 56" preserveAspectRatio="xMidYMin slice" height="56" width="100%">
      <path
        d="M0 6q75 34 150 0t150 0 150 0 150 0 150 0 150 0 150 0 150 0"
        fill="none"
        stroke="var(--hero-ink-soft)"
        strokeWidth="2"
      />
      {Array.from({ length: 31 }, (_, i) => {
        const x = 20 + i * 38;
        const t = (x % 150) / 150;
        const y = 6 + 68 * t * (1 - t);
        return (
          <g key={x} data-anim="twinkle">
            <rect x={x - 3} y={y} width="6" height="5" fill="var(--hero-ink-soft)" />
            <ellipse cx={x} cy={y + 12} rx="6" ry="8" fill={colors[i % colors.length]} />
          </g>
        );
      })}
    </svg>
  );
}
