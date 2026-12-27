import type { Tone } from '../../lib/plates';
import type { Theme } from '../../lib/theme';

export type Rgb = [number, number, number];

/** The four colours of the moving background, from shade to highlight. */
export interface Palette {
  deep: Rgb;
  room: Rgb;
  rich: Rgb;
  cream: Rgb;
}

const WHITE: Rgb = [1, 1, 1];
const CREAM: Rgb = [1, 0.9, 0.74];

/** How strongly a photo may light the room. */
export const LIGHT_MIX = 0.21;

export const toRgb = (color: string): Rgb => {
  const parts = color.startsWith('#') ? color.match(/[\da-f]{2}/gi)!.map((pair) => parseInt(pair, 16)) : color.match(/\d+/g)!.map(Number);
  return parts.slice(0, 3).map((part) => part / 255) as Rgb;
};

export const toHex = (color: Rgb) => `#${color.map((part) => Math.round(Math.min(part, 1) * 255).toString(16).padStart(2, '0')).join('')}`;

export const mix = (a: Rgb, b: Rgb, part: number) => a.map((value, i) => value + (b[i]! - value) * part) as Rgb;

const brighter = (color: Rgb, times: number) => color.map((part) => Math.min(part * times, 1)) as Rgb;

/** What a dish makes of the room: its own deep colour, or white with a little of that colour in the folds. */
export function paletteFor(tone: Tone, theme: Theme): Palette {
  if (theme === 'white') {
    const color = toRgb(tone.bg);
    return { deep: mix(WHITE, color, 0.17), room: mix(WHITE, color, 0.07), rich: WHITE, cream: WHITE };
  }
  const room = toRgb(tone.room);
  return { deep: brighter(room, 0.72), room, rich: brighter(room, 1.45), cream: mix(room, CREAM, 0.2) };
}

export const blend = (a: Palette, b: Palette, part: number): Palette => ({
  deep: mix(a.deep, b.deep, part),
  room: mix(a.room, b.room, part),
  rich: mix(a.rich, b.rich, part),
  cream: mix(a.cream, b.cream, part),
});
