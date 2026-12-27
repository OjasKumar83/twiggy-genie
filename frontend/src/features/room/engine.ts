import { MOTION_OK } from '../../lib/motion';
import { DEFAULT_TONE, type Tone } from '../../lib/plates';
import { themeNow } from '../../lib/theme';
import { blend, LIGHT_MIX, mix, type Palette, paletteFor, toHex, toRgb } from './palette';
import { createStir } from './stir';
import { createPainter, type Look, type Painter } from './swirl';

/** The picture is soft, so it is painted small and stretched. */
const WIDEST = 640;
const FRAME_MS = 1000 / 30;
/** With nobody touching the page, the swirl slows down and stops, and costs nothing. */
const REST_AFTER_MS = 5000;
/** Average time between frames that means this device is struggling. */
const TOO_SLOW_MS = 70;

const colors = paletteFor(DEFAULT_TONE, 'white');
const look: Look = { ...colors, time: 40, glow: [1, 0.8, 0.5], light: [0.5, 0.5, 0] };
const aim = { colors, glow: look.glow, light: 0 };
/** The dish whose colour the room has. */
let dish: Tone = DEFAULT_TONE;
const stir = createStir();

let painter: Painter | null | undefined;
let host: HTMLElement | null = null;
let lamp: { over: Element; from: number } | null = null;
let cooking = false;
let pace = 0;
let touchedAt = 0;
let frame = 0;
let paintedAt = 0;
let slowness = FRAME_MS;
let struggling = false;
/** Where the pointer is on the screen, and where in the picture it was at the last frame. */
let hand: { x: number; y: number } | null = null;
let spoon: { x: number; y: number } | null = null;
let motion: MediaQueryList;

const apart = (a: Palette, b: Palette) => a.deep.reduce((sum, value, i) => sum + Math.abs(value - b.deep[i]!), 0);

const still = () => struggling || !motion.matches;

/** A place on the screen, as a share of the picture, from its bottom left. */
function place(x: number, y: number) {
  const box = painter!.canvas.getBoundingClientRect();
  return { x: (x - box.left) / box.width, y: 1 - (y - box.top) / box.height };
}

function paint() {
  if (!painter || !host) return;
  if (lamp) {
    // The light stays with its photo while the page scrolls.
    const box = lamp.over.getBoundingClientRect();
    const at = place(box.left + lamp.from * box.width, box.bottom);
    look.light = [at.x, at.y, look.light[2]];
  }
  painter.paint(look, stir.picture());
}

function step(now: number) {
  frame = 0;
  if (!painter || !host || document.hidden) return;
  const gap = now - paintedAt;
  if (gap < FRAME_MS - 4) {
    frame = requestAnimationFrame(step);
    return;
  }
  const seconds = Math.min(gap, 100) / 1000;
  paintedAt = now;
  if (gap < 400) {
    slowness += (gap - slowness) * 0.05;
    struggling ||= slowness > TOO_SLOW_MS;
  }

  const calm = still();
  const part = calm ? 1 : 1 - Math.exp(-seconds * 3.2);
  Object.assign(look, blend(look, aim.colors, part));
  look.glow = mix(look.glow, aim.glow, part);
  look.light = [look.light[0], look.light[1], look.light[2] + (aim.light - look.light[2]) * part];

  const wanted = cooking ? 5 : now - touchedAt < REST_AFTER_MS ? 1 : 0;
  pace = calm ? 0 : pace + (wanted - pace) * (1 - Math.exp(-seconds * 1.5));
  look.time += seconds * pace;
  if (hand) {
    const at = place(hand.x, hand.y);
    if (spoon) stir.drag(at.x, at.y, at.x - spoon.x, at.y - spoon.y);
    spoon = at;
  }
  const stirred = stir.settle(seconds);
  paint();

  const changing = apart(look, aim.colors) + Math.abs(aim.light - look.light[2]) > 0.004;
  if (!calm && (pace > 0.02 || stirred || changing)) frame = requestAnimationFrame(step);
}

function wake() {
  touchedAt = performance.now();
  if (frame || !painter || !host) return;
  paintedAt = touchedAt;
  frame = requestAnimationFrame(step);
}

/** Works out the room's colours again, for a new dish or a new look. Cards and buttons follow the same colour. */
function recolor() {
  aim.colors = paletteFor(dish, themeNow());
  const plain = toHex(aim.colors.room);
  document.documentElement.style.setProperty('--room', plain);
  document.querySelector('meta[name=theme-color]')?.setAttribute('content', plain);
}

function fit() {
  if (!painter || !host) return;
  const { clientWidth, clientHeight } = host;
  const scale = Math.min(1, WIDEST / Math.max(clientWidth, clientHeight, 1));
  painter.canvas.width = Math.max(1, Math.round(clientWidth * scale));
  painter.canvas.height = Math.max(1, Math.round(clientHeight * scale));
  paint();
}

function start() {
  motion = window.matchMedia(MOTION_OK);
  recolor();
  Object.assign(look, aim.colors);
  painter = createPainter();
  if (!painter) return;
  painter.canvas.addEventListener('webglcontextlost', () => {
    // The plain colour underneath takes over.
    painter?.canvas.remove();
    painter = null;
  });
  window.addEventListener(
    'pointermove',
    (event) => {
      if (!painter || still()) return;
      // Only noted here: a mouse can report a thousand times a second, and the picture needs it 30 times.
      hand = { x: event.clientX, y: event.clientY };
      wake();
    },
    { passive: true },
  );
  // A new touch or a scrolled page is a new start, not one long stroke.
  const lift = () => {
    hand = spoon = null;
    wake();
  };
  window.addEventListener('pointerdown', lift, { passive: true });
  window.addEventListener('scroll', lift, { passive: true });
  document.addEventListener('visibilitychange', wake);
}

/** The one background behind every page. There is a single picture, and it moves to whichever page is open. */
export const room = {
  /** Puts the picture in this element. Returns how to take it out again. */
  mount(into: HTMLElement) {
    if (painter === undefined) start();
    host = into;
    if (painter) into.append(painter.canvas);
    fit();
    wake();
    const sizes = new ResizeObserver(fit);
    sizes.observe(into);
    return () => {
      sizes.disconnect();
      if (host === into) host = null;
    };
  },

  /** Changes the colour of the room; the picture melts into it. */
  tint(tone: Tone) {
    dish = tone;
    recolor();
    wake();
  },

  /** Shows a new look at once. */
  repaint() {
    recolor();
    Object.assign(look, aim.colors);
    paint();
  },

  /** Lights the room from under an element, in this colour. */
  light(over: Element, x: number, color: string) {
    const box = over.getBoundingClientRect();
    lamp = { over, from: (x - box.left) / Math.max(box.width, 1) };
    aim.glow = toRgb(color);
    aim.light = LIGHT_MIX;
    wake();
  },

  dim() {
    aim.light = 0;
    wake();
  },

  /** A dish falls in here. */
  drop(from: Element) {
    if (!painter || !host || still()) return;
    const box = from.getBoundingClientRect();
    const at = place(box.left + box.width / 2, box.top + box.height / 2);
    stir.drop(at.x, at.y);
    wake();
  },

  /** While Genie works, the pot is stirred faster. */
  cook(on: boolean) {
    cooking = on;
    wake();
  },
};
