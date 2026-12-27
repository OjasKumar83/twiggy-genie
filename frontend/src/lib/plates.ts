import { APP_PATH } from './config';
import { baseDishName, dishSlug } from './dishImage';

export interface Tone {
  /** The stage, and the words on it. */
  bg: string;
  ink: string;
  /** The same colour, deep and quiet, for the rest of the page. */
  room: string;
}

const WHITE = '#FFFFFF';
const INK = '#14161A';

/** Dishes photographed from above and cut out round, each with the colour that suits it best. */
export const PLATES: Record<string, Tone> = {
  'Masala Dosa': { bg: '#12513D', ink: WHITE, room: '#0A3427' },
  'Paneer Butter Masala': { bg: '#F5B83D', ink: INK, room: '#48290A' },
  'Egg Biryani': { bg: '#4C1D3D', ink: WHITE, room: '#401734' },
  'Idli Sambar': { bg: '#FFB69B', ink: INK, room: '#4B2317' },
  'Mutton Biryani': { bg: '#0D4F5C', ink: WHITE, room: '#093643' },
  'Pav Bhaji': { bg: '#C23C1B', ink: WHITE, room: '#4C1A11' },
  'Rogan Josh': { bg: '#1B3556', ink: WHITE, room: '#152C52' },
  'Dal Makhani': { bg: '#E5A45C', ink: INK, room: '#472A12' },
  'Veg Thali': { bg: '#3B2456', ink: WHITE, room: '#321D4C' },
  Rasmalai: { bg: '#F6C3D2', ink: INK, room: '#4F1C33' },
  'Kadai Paneer': { bg: '#F9DC7C', ink: INK, room: '#472F06' },
  'Crab Masala': { bg: '#0E5F63', ink: WHITE, room: '#083B40' },
  'Grilled Chicken Bowl': { bg: '#A9D6EC', ink: INK, room: '#10344B' },
  'Quinoa Salad': { bg: '#FF9270', ink: INK, room: '#4C1F19' },
  'Millet Khichdi': { bg: '#28418C', ink: WHITE, room: '#1B2B63' },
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
