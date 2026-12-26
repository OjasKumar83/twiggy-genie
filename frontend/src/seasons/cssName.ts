/** "heroInkSoft" -> "--hero-ink-soft", "deco1" -> "--deco1". */
export const cssName = (token: string) =>
  `--${token.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`)}`;
