import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { contrast } from '../test/contrast';

const css = readFileSync(new URL('./tokens.css', import.meta.url), 'utf8');
const colors = Object.fromEntries(Array.from(css.matchAll(/--([\w-]+): (#[0-9a-f]{6});/g), (m) => [m[1]!, m[2]!]));

describe('colours meet WCAG AA', () => {
  it.each([
    ['ink', 'bg'],
    ['ink', 'surface'],
    ['ink', 'surface-alt'],
    ['ink-soft', 'bg'],
    ['ink-soft', 'surface'],
    ['ink-soft', 'surface-alt'],
    ['accent-strong', 'bg'],
    ['accent-strong', 'surface'],
    ['accent-strong', 'surface-alt'],
    ['on-accent', 'accent'],
    ['on-accent-soft', 'accent-soft'],
    ['ink', 'accent-soft'],
    ['ink-soft', 'accent-soft'],
    ['surface', 'ink'],
  ])('%s on %s reads at 4.5:1 or better', (front, back) => {
    expect(contrast(colors[front]!, colors[back]!)).toBeGreaterThanOrEqual(4.5);
  });

  // Input borders and marks are not text, so they need 3:1.
  it.each([
    ['line-strong', 'surface'],
    ['line-strong', 'bg'],
    ['accent', 'bg'],
    ['accent', 'surface'],
  ])('%s stands out from %s at 3:1 or better', (front, back) => {
    expect(contrast(colors[front]!, colors[back]!)).toBeGreaterThanOrEqual(3);
  });
});
