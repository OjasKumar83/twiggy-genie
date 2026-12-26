export type SeasonId =
  | 'holiday'
  | 'new-year'
  | 'winter'
  | 'spring'
  | 'summer'
  | 'rainy'
  | 'autumn'
  | 'chill';

export type SceneId =
  | 'lights'
  | 'fireworks'
  | 'mist'
  | 'blossom'
  | 'sun'
  | 'rain'
  | 'leaves'
  | 'moon';

export interface SeasonColors {
  bg: string;
  surface: string;
  surfaceAlt: string;
  ink: string;
  inkSoft: string;
  line: string;
  lineStrong: string;
  accent: string;
  onAccent: string;
  accentStrong: string;
  accentSoft: string;
  onAccentSoft: string;
  heroBg: string;
  heroInk: string;
  heroInkSoft: string;
  heroButton: string;
  onHeroButton: string;
  deco1: string;
  deco2: string;
  deco3: string;
}

/** Only colours, scene, greeting and suggested dishes differ between seasons; layout never does. */
export interface Season {
  id: SeasonId;
  label: string;
  /** "MM-DD", inclusive. A start after the end means the season runs over New Year. */
  start: string;
  end: string;
  scene: SceneId;
  greeting: string;
  tagline: string;
  dishesTitle: string;
  dishes: string[];
  colors: SeasonColors;
}
