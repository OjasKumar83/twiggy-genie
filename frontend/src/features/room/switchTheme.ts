import { useSyncExternalStore } from 'react';
import { flushSync } from 'react-dom';
import { MOTION_OK } from '../../lib/motion';
import { saveTheme, type Theme, themeNow } from '../../lib/theme';
import { room } from './engine';

const watching = new Set<() => void>();

export const useTheme = () =>
  useSyncExternalStore((tell) => {
    watching.add(tell);
    return () => watching.delete(tell);
  }, themeNow);

function apply(theme: Theme) {
  saveTheme(theme);
  room.repaint();
  watching.forEach((tell) => tell());
}

/** Changes the look. It spreads over the page from the control that was pressed, like a lamp being turned on. */
export function switchTheme(theme: Theme, from: Element) {
  if (theme === themeNow()) return;
  if (!document.startViewTransition || !window.matchMedia(MOTION_OK).matches) {
    apply(theme);
    return;
  }
  const root = document.documentElement;
  const box = from.getBoundingClientRect();
  const x = box.left + box.width / 2;
  const y = box.top + box.height / 2;
  const far = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));

  root.dataset.switching = '';
  const change = document.startViewTransition(() => flushSync(() => apply(theme)));
  change.ready
    .then(() =>
      root.animate(
        { clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${far}px at ${x}px ${y}px)`] },
        { duration: 650, easing: 'cubic-bezier(0.4, 0, 0.1, 1)', pseudoElement: '::view-transition-new(root)' },
      ),
    )
    .catch(() => {}); // the browser skipped the animation; the look has changed all the same
  void change.finished.finally(() => delete root.dataset.switching);
}
