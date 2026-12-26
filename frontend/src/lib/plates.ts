import { APP_PATH } from './config';
import { baseDishName, dishSlug } from './dishImage';

export interface Tone {
  bg: string;
  ink: string;
}

const WHITE = '#FFFFFF';
const INK = '#14161A';

/** Dishes photographed from above and cut out round, each with the colour that suits it best. */
export const PLATES: Record<string, Tone> = {
  'Masala Dosa': { bg: '#12513D', ink: WHITE },
  'Paneer Butter Masala': { bg: '#F5B83D', ink: INK },
  'Egg Biryani': { bg: '#4C1D3D', ink: WHITE },
  'Idli Sambar': { bg: '#FFB69B', ink: INK },
  'Mutton Biryani': { bg: '#0D4F5C', ink: WHITE },
  'Pav Bhaji': { bg: '#C23C1B', ink: WHITE },
  'Rogan Josh': { bg: '#1B3556', ink: WHITE },
  'Dal Makhani': { bg: '#E5A45C', ink: INK },
  'Veg Thali': { bg: '#3B2456', ink: WHITE },
  Rasmalai: { bg: '#F6C3D2', ink: INK },
  'Kadai Paneer': { bg: '#F9DC7C', ink: INK },
  'Crab Masala': { bg: '#0E5F63', ink: WHITE },
  'Grilled Chicken Bowl': { bg: '#A9D6EC', ink: INK },
  'Quinoa Salad': { bg: '#FF9270', ink: INK },
  'Millet Khichdi': { bg: '#28418C', ink: WHITE },
};

export const DEFAULT_TONE: Tone = PLATES['Masala Dosa']!;

const TONES = Object.values(PLATES);

/** The dish's own colour, or one that always stays the same for that name. */
export function toneFor(name: string): Tone {
  const base = baseDishName(name);
  const sum = Array.from(base).reduce((total, letter) => total + letter.charCodeAt(0), 0);
  return PLATES[base] ?? TONES[sum % TONES.length]!;
}

export const hasPlate = (name: string) => baseDishName(name) in PLATES;

export const plateImage = (name: string) => `${APP_PATH}plates/${dishSlug(name)}.webp`;

/** Cut-out dishes for the table: the ones asked for first, then the rest. */
export const platesFirst = (names: string[]) => [...new Set([...names.filter(hasPlate), ...Object.keys(PLATES)])];

/** Which of these dishes to picture: the first with a plate, or simply the first. */
export const bestPlate = (names: string[]) => names.find(hasPlate) ?? names[0] ?? '';
