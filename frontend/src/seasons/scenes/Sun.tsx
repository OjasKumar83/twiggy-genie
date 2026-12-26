/** Summer: bright sun, ripe mangoes and a tall glass of lassi. */

const Mango = ({ x, y, tilt }: { x: number; y: number; tilt: number }) => (
  <g transform={`translate(${x} ${y}) rotate(${tilt})`}>
    <path d="M0-34c34-6 52 22 40 46S-6 52-30 34-28-30 0-34Z" fill="var(--deco1)" />
    <path d="M2-34c4-16 22-24 40-20-4 16-20 26-40 20Z" fill="var(--deco3)" />
  </g>
);

export function SunScene() {
  return (
    <>
      <g transform="translate(286 96)">
        <g data-anim="spin">
          {Array.from({ length: 16 }, (_, i) => (
            <path key={i} d="M62 0h22" stroke="var(--deco1)" strokeWidth="8" strokeLinecap="round" transform={`rotate(${i * 22.5})`} />
          ))}
          <circle r="50" fill="var(--deco1)" />
          <circle r="36" fill="#FFC23C" />
        </g>
      </g>
      <g data-anim="float">
        <path d="M150 130h76l-12 160h-52Z" fill="var(--surface)" />
        <path d="M157 164h62l-9 118h-44Z" fill="#FFCB52" />
        <path d="M194 164 216 80h26" fill="none" stroke="var(--deco2)" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" />
        <circle cx="176" cy="200" r="7" fill="#fff" opacity="0.7" />
        <circle cx="198" cy="234" r="5" fill="#fff" opacity="0.7" />
      </g>
      <Mango x={88} y={258} tilt={-10} />
      <Mango x={296} y={262} tilt={16} />
      <path d="M25 304q25-14 50 0t50 0 50 0 50 0 50 0 50 0 50 0" fill="none" stroke="var(--deco3)" strokeWidth="12" strokeLinecap="round" />
    </>
  );
}
