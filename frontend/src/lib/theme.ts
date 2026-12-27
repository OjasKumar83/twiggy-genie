/** White: rooms in daylight, with a hint of the food's colour. Colour: rooms as deep as the food. */
export type Theme = 'white' | 'colour';

/** The same name is in public/theme.js. */
const KEY = 'twiggy-theme';

export const themeNow = (): Theme => (document.documentElement.dataset.theme === 'colour' ? 'colour' : 'white');

/** Every colour in the stylesheets follows this one attribute. */
export function saveTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme;
  try {
    localStorage.setItem(KEY, theme);
  } catch {
    // Storage is blocked: the choice lasts until the page is closed.
  }
}
