/** Autumn festivals: a full thali, clay lamps and drifting leaves. */

import { scatter } from './parts';

const Lamp = ({ x, y }: { x: number; y: number }) => (
  <g transform={`translate(${x} ${y})`}>
    <path data-anim="twinkle" d="M0-34c12 14 12 26 0 30-12-4-12-16 0-30Z" fill="var(--deco3)" />
    <path d="M-30 0h60c-4 18-16 24-30 24S-26 18-30 0Z" fill="var(--deco2)" />
  </g>
);

export function LeavesScene() {
  return (
    <>
      <g>
        {scatter(14, 370, 130).map(({ x, y, i }) => (
          <g key={i} data-anim="fall">
            <path
              d="M0 0c8-12 24-12 30 0-6 12-22 12-30 0Z"
              fill={i % 2 ? 'var(--deco1)' : 'var(--deco3)'}
              transform={`translate(${x} ${y}) rotate(${i * 41})`}
            />
          </g>
        ))}
      </g>
      <ellipse cx="200" cy="286" rx="140" ry="18" fill="#000" opacity="0.1" />
      <ellipse cx="200" cy="228" rx="128" ry="66" fill="var(--surface)" />
      <ellipse cx="200" cy="226" rx="110" ry="54" fill="none" stroke="var(--deco1)" strokeWidth="3" />
      {[
        [138, 214, 'var(--deco1)'],
        [186, 196, 'var(--deco3)'],
        [238, 202, 'var(--deco2)'],
      ].map(([x, y, fill]) => (
        <g key={x}>
          <ellipse cx={x} cy={y} rx="24" ry="15" fill="var(--hero-bg)" />
          <ellipse cx={x} cy={Number(y) + 2} rx="18" ry="10" fill={String(fill)} />
        </g>
      ))}
      <path d="M160 260a38 20 0 0 1 76 0Z" fill="var(--hero-bg)" />
      <circle cx="262" cy="244" r="13" fill="#8A3B12" />
      <circle cx="282" cy="234" r="13" fill="#9C4416" />
      <Lamp x={52} y={278} />
      <Lamp x={352} y={278} />
    </>
  );
}
