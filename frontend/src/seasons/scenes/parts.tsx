/** Shapes shared by several scenes. data-anim names are animated by useSceneMotion. */

/** An even but irregular spread of points (R2 sequence), the same on every visit. */
export const scatter = (count: number, width: number, height: number) =>
  Array.from({ length: count }, (_, i) => ({
    x: ((0.5 + (i + 1) * 0.754878) % 1) * width + 4,
    y: ((0.5 + (i + 1) * 0.56984) % 1) * height + 4,
    i,
  }));

export function Steam({ x, y, color = 'var(--hero-ink-soft)' }: { x: number; y: number; color?: string }) {
  return (
    <g fill="none" stroke={color} strokeWidth="5" strokeLinecap="round" opacity="0.7">
      {[0, 26, 52].map((offset) => (
        <path key={offset} data-anim="rise" d={`M${x + offset} ${y}c-10-12 10-20 0-34`} />
      ))}
    </g>
  );
}

/**
 * Carries a ground shape on to the left edge of the panel. Narrow screens only: on wide ones the words
 * sit there. The right side runs on past the panel inside each scene's own path.
 */
export function LeftGround({ y, fill, opacity }: { y: number; fill: string; opacity?: number }) {
  return (
    <path
      className="ground-left"
      d={`M-600 320V${y + 6}C-400 ${y - 14}-160 ${y - 14} 0 ${y}S70 ${y + 6} 90 ${y + 6}V320Z`}
      fill={fill}
      opacity={opacity}
    />
  );
}
