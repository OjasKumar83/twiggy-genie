/** Cool evenings: a crescent moon and a pot simmering at home. */

import { LeftGround, scatter, Steam } from './parts';

export function MoonScene() {
  return (
    <>
      <g fill="var(--deco1)">
        {scatter(14, 380, 130).map(({ x, y, i }) => (
          <circle key={i} data-anim="twinkle" cx={x} cy={y + 14} r={i % 3 ? 2.5 : 4} />
        ))}
      </g>
      <path data-anim="float" d="M306 34a58 58 0 1 0 56 86 50 50 0 0 1-56-86Z" fill="var(--deco2)" />
      <LeftGround y={290} fill="var(--deco3)" opacity={0.45} />
      <path d="M-6 320c50-108 150-108 216-72s130-44 210-8c70 24 180 10 400 14v66Z" fill="var(--deco3)" opacity="0.45" />
      <Steam x={172} y={190} />
      <ellipse cx="200" cy="304" rx="108" ry="10" fill="#000" opacity="0.12" />
      <path d="M118 222h164v42a42 36 0 0 1-42 36h-80a42 36 0 0 1-42-36Z" fill="var(--deco1)" />
      <rect x="106" y="212" width="188" height="16" rx="8" fill="var(--hero-ink)" />
      <path d="M106 248H86m208 0h20" stroke="var(--hero-ink)" strokeWidth="10" strokeLinecap="round" />
      <path d="M180 212a20 12 0 0 1 40 0" fill="var(--deco1)" />
    </>
  );
}
