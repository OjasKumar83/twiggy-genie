/** Winter: hills in the morning mist and a steaming bowl. */

import { LeftGround, Steam } from './parts';

export function MistScene() {
  return (
    <>
      <circle cx="300" cy="90" r="42" fill="var(--deco2)" />
      <path d="M-6 320 90 140l60 70 70-100 108 136 36-40 52 114Z" fill="var(--deco3)" opacity="0.55" />
      <LeftGround y={298} fill="var(--deco3)" />
      <path d="M-6 320c50-60 150-52 216-30s130-42 210-12c60 16 170 4 390 2v40Z" fill="var(--deco3)" />
      <g data-anim="float" stroke="var(--surface)" strokeWidth="14" strokeLinecap="round" opacity="0.8">
        <path d="M20 190h120M230 212h140" />
      </g>
      <Steam x={172} y={198} />
      <ellipse cx="200" cy="304" rx="104" ry="11" fill="#000" opacity="0.12" />
      <path d="M102 224h196c-4 50-42 76-98 76s-94-26-98-76Z" fill="var(--deco1)" />
      <ellipse cx="200" cy="224" rx="98" ry="14" fill="var(--hero-ink)" />
      <ellipse cx="200" cy="224" rx="84" ry="9" fill="#E8913A" />
      <path d="M130 254h140" stroke="var(--surface)" strokeWidth="7" strokeLinecap="round" strokeDasharray="2 16" />
    </>
  );
}
