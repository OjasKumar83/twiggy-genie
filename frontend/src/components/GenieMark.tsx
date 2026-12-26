/**
 * PLACEHOLDER. The brand signature (mascot and logo) is not decided yet.
 * Replace the drawing here; every Genie avatar in the app uses this component.
 */
export function GenieMark({ size = 40 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden>
      <rect width="32" height="32" rx="10" fill="var(--accent)" />
      <path d="M7 17h18a9 9 0 0 1-18 0Z" fill="var(--on-accent)" />
      <path
        d="M13 13c-2-2 2-3.4 0-6M19 13c-2-2 2-3.4 0-6"
        stroke="var(--on-accent)"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
      />
    </svg>
  );
}
