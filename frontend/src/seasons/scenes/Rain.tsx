/** Rainy season: clouds, an umbrella and hot chai. */

import { scatter, Steam } from './parts';

const Cloud = ({ x, y, s }: { x: number; y: number; s: number }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path data-anim="float" d="M20 50a26 26 0 0 1 8-50 36 36 0 0 1 66-6 28 28 0 0 1 14 56Z" fill="var(--deco3)" />
  </g>
);

export function RainScene() {
  return (
    <>
      <g stroke="var(--deco1)" strokeWidth="4" strokeLinecap="round">
        {scatter(34, 390, 210).map(({ x, y, i }) => (
          <path key={i} data-anim="rain" d={`M${x} ${y + 30}l-5 14`} />
        ))}
      </g>
      <Cloud x={20} y={30} s={1.05} />
      <Cloud x={244} y={20} s={1.2} />
      <g>
        <path d="M96 186c4-62 54-92 104-92s100 30 104 92q-26-22-52 0-26-22-52 0-26-22-52 0-26-22-52 0Z" fill="var(--deco2)" />
        <path d="M200 182v80a13 13 0 0 1-26 0M200 94V80" fill="none" stroke="var(--hero-ink)" strokeWidth="7" strokeLinecap="round" />
      </g>
      <ellipse cx="200" cy="304" rx="150" ry="10" fill="var(--deco1)" opacity="0.3" />
      <Steam x={246} y={232} />
      <path d="M236 244h70l-8 52a10 10 0 0 1-10 8h-34a10 10 0 0 1-10-8Z" fill="var(--surface)" />
      <path d="M306 256h10a14 14 0 0 1 0 28h-14" fill="none" stroke="var(--surface)" strokeWidth="8" />
      <path d="M240 260h62" stroke="var(--deco2)" strokeWidth="8" />
    </>
  );
}
