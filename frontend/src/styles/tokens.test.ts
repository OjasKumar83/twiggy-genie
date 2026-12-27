import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { LIGHT_MIX, mix, paletteFor, type Rgb, toHex, toRgb } from '../features/room/palette';
import { DEFAULT_TONE, PLATES } from '../lib/plates';
import type { Theme } from '../lib/theme';
import { contrast } from '../test/contrast';

const css = readFileSync(new URL('./tokens.css', import.meta.url), 'utf8');
const [white, rest] = css.split("[data-theme='colour']") as [string, string];
const [colour, paper] = rest.split('[data-paper]') as [string, string];
const read = (block: string) => Object.fromEntries(Array.from(block.matchAll(/--([\w-]+): ([^;]+);/g), (m) => [m[1]!, m[2]!]));
const TOKENS: Record<Theme, Record<string, string>> = { white: read(white), colour: { ...read(white), ...read(colour) } };
const PAPER = read(paper);

const WHITE: Rgb = [1, 1, 1];
/** How much white a card adds to what is behind it. */
const cardWhite = (theme: Theme) => Number(TOKENS[theme].card!.match(/\/ ([\d.]+)\)/)![1]);

/** What a token looks like in a room: a plain colour, or the room mixed with one. */
function inRoom(theme: Theme, token: string, room: Rgb): string {
  const value = TOKENS[theme][token]!;
  const mixed = value.match(/^color-mix\(in srgb, var\(--room\) (\d+)%, (white|black|#\w{6})\)$/);
  if (!mixed) return value;
  const other = mixed[2] === 'white' ? WHITE : mixed[2] === 'black' ? ([0, 0, 0] as Rgb) : toRgb(mixed[2]!);
  return toHex(mix(other, room, Number(mixed[1]) / 100));
}

const rooms = (['white', 'colour'] as const).flatMap((theme) => Object.entries(PLATES).map(([name, tone]) => ({ theme, name, tone })));

describe.each(rooms)('text in the $theme room of $name', ({ theme, tone }) => {
  const tokens = TOKENS[theme];
  const { deep, room, rich } = paletteFor(tone, theme);
  // The widest parts of the moving background. Its cream threads are thinner than a letter.
  const backs = [deep, room, rich];
  const cards = backs.map((back) => mix(back, WHITE, cardWhite(theme)));

  it.each(['ink', 'ink-soft', 'accent-strong', 'danger', 'success', 'warn-ink', 'veg', 'nonveg', 'egg'])('%s reads everywhere at 4.5:1', (token) => {
    for (const back of [...[...backs, ...cards].map(toHex), inRoom(theme, 'surface', room), inRoom(theme, 'surface-alt', room)]) {
      expect(contrast(tokens[token]!, back)).toBeGreaterThanOrEqual(4.5);
    }
  });

  it('full ink reads where a photo lights the background, whatever its colour', () => {
    for (const glow of [[1, 1, 0.8], [1, 0.3, 0.1]] as Rgb[]) {
      for (const back of backs) expect(contrast(tokens.ink!, toHex(mix(back, glow, LIGHT_MIX)))).toBeGreaterThanOrEqual(4.5);
    }
  });

  it.each([
    ['on-accent-soft', 'accent-soft'],
    ['ink', 'accent-soft'],
    ['danger', 'danger-soft'],
    ['success', 'success-soft'],
    ['warn-ink', 'warn-soft'],
  ])('%s reads on %s', (front, back) => {
    expect(contrast(tokens[front]!, inRoom(theme, back, room))).toBeGreaterThanOrEqual(4.5);
  });

  // Borders, marks and focus rings are not text, so they need 3:1.
  it.each(['accent', 'focus', 'star'])('%s stands out at 3:1', (token) => {
    for (const back of [...backs, ...cards]) expect(contrast(tokens[token]!, toHex(back))).toBeGreaterThanOrEqual(3);
  });

  it('a field has a border you can see', () => {
    const line = tokens['line-strong']!;
    expect(contrast(line.startsWith('#') ? line : toHex(mix(room, WHITE, 0.5)), toHex(room))).toBeGreaterThanOrEqual(3);
  });
});

it('the page opens in the same colour the background starts with', () => {
  for (const theme of ['white', 'colour'] as const) expect(TOKENS[theme].room).toBe(toHex(paletteFor(DEFAULT_TONE, theme).room));
});

it('buttons and the paper bill read at 4.5:1', () => {
  for (const tokens of Object.values(TOKENS)) expect(contrast(tokens['on-accent']!, tokens.accent!)).toBeGreaterThanOrEqual(4.5);
  for (const token of ['ink', 'ink-soft', 'success']) expect(contrast(PAPER[token]!, PAPER.surface!)).toBeGreaterThanOrEqual(4.5);
});
