/** Spring: a flowering branch over fresh green leaves. */

import { LeftGround, scatter } from './parts';

const Flower = ({ x, y, s }: { x: number; y: number; s: number }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <g data-anim="float">
      {[0, 72, 144, 216, 288].map((angle) => (
        <ellipse key={angle} cx="0" cy="-17" rx="12" ry="18" fill="var(--deco1)" transform={`rotate(${angle})`} />
      ))}
      <circle r="9" fill="var(--deco2)" />
    </g>
  </g>
);

export function BlossomScene() {
  return (
    <>
      <path
        d="M660 4C560 8 480 20 400 40C320 60 270 80 220 130S120 200 40 196M270 92c-6-30-30-48-56-52M190 156c10 30 36 44 70 44"
        fill="none"
        stroke="#7A4A35"
        strokeWidth="9"
        strokeLinecap="round"
      />
      {[
        [150, 188, -30],
        [296, 80, 40],
        [232, 196, 20],
        [108, 190, 200],
        [250, 112, 110],
      ].map(([x, y, angle]) => (
        <path key={x} d="M0 0c14-18 38-18 50 0-12 18-36 18-50 0Z" fill="var(--deco3)" transform={`translate(${x} ${y}) rotate(${angle})`} />
      ))}
      <Flower x={214} y={38} s={1} />
      <Flower x={306} y={66} s={1.3} />
      <Flower x={212} y={138} s={1.15} />
      <Flower x={268} y={204} s={0.95} />
      <Flower x={52} y={194} s={1.2} />
      <Flower x={378} y={44} s={0.8} />
      <g fill="var(--deco1)">
        {scatter(12, 380, 160).map(({ x, y, i }) => (
          <ellipse key={i} data-anim="fall" cx={x} cy={y + 90} rx="6" ry="4" opacity="0.8" />
        ))}
      </g>
      <LeftGround y={298} fill="var(--deco3)" />
      <path d="M-4 320c34-38 130-38 204-28s150-42 220-10c60 22 160 6 396 0v38Z" fill="var(--deco3)" />
    </>
  );
}
