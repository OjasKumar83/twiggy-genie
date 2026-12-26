/** New Year: fireworks over the city at midnight. */

import { yearInIndia, monthDayInIndia } from '../date';
import { scatter } from './parts';

const comingYear = () => yearInIndia() + (monthDayInIndia() >= '07-01' ? 1 : 0);

function Burst({ x, y, r, color }: { x: number; y: number; r: number; color: string }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <g data-anim="burst">
        {Array.from({ length: 14 }, (_, i) => (
          <g key={i} transform={`rotate(${(i * 360) / 14})`}>
            <path d={`M${r * 0.3} 0H${r * 0.8}`} stroke={color} strokeWidth="4" strokeLinecap="round" />
            <circle cx={r} cy="0" r="3.5" fill={color} />
          </g>
        ))}
        <circle r={r * 0.1} fill={color} />
      </g>
    </g>
  );
}

const TOWERS = [
  [0, 56],
  [34, 82],
  [78, 44],
  [116, 72],
  [156, 52],
  [236, 58],
  [272, 76],
  [316, 48],
  [352, 70],
] as const;

export function FireworksScene() {
  return (
    <>
      <Burst x={104} y={92} r={70} color="var(--deco1)" />
      <Burst x={296} y={70} r={56} color="var(--deco2)" />
      <Burst x={208} y={104} r={34} color="var(--deco3)" />
      <text
        x="200"
        y="222"
        textAnchor="middle"
        fontFamily="var(--font-display)"
        fontSize="78"
        fontWeight="800"
        letterSpacing="2"
        fill="var(--hero-ink)"
      >
        {comingYear()}
      </text>
      {TOWERS.map(([x, height]) => (
        <g key={x}>
          <rect x={x} y={320 - height} width="40" height={height} fill="#060B1D" />
          {Array.from({ length: Math.floor(height / 22) }, (_, row) => (
            <path
              key={row}
              d={`M${x + 9} ${328 - height + row * 20}h7m9 0h7`}
              stroke="var(--deco1)"
              strokeWidth="6"
              opacity={row % 2 ? 0.45 : 0.9}
            />
          ))}
        </g>
      ))}
    </>
  );
}

export function ConfettiOverlay() {
  const colors = ['var(--deco1)', 'var(--deco2)', 'var(--deco3)', 'var(--hero-ink)'];
  return (
    <svg viewBox="0 0 1200 120" preserveAspectRatio="xMidYMin slice" height="120" width="100%">
      {scatter(34, 1190, 60).map(({ x, y, i }) => (
        <g key={i} data-anim="fall">
          <rect x={x} y={y} width="7" height="13" rx="2" fill={colors[i % 4]} transform={`rotate(${i * 47} ${x} ${y})`} />
        </g>
      ))}
    </svg>
  );
}
