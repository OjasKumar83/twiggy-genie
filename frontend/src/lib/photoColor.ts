const SIDE = 24;

/** The colour a photo would throw on a wall: vivid parts count most; near black and near white barely count. */
export function glowOf(pixels: ArrayLike<number>): string {
  const sum = [0, 0, 0];
  for (let i = 0; i < pixels.length; i += 4) {
    const rgb = [pixels[i]!, pixels[i + 1]!, pixels[i + 2]!];
    const high = Math.max(...rgb);
    const vivid = high ? (high - Math.min(...rgb)) / high : 0;
    const weight = 0.001 + vivid ** 2 * (high / 255);
    rgb.forEach((value, channel) => (sum[channel]! += value * weight));
  }
  // Light only ever brightens, so a dark curry glows amber instead of turning the page brown.
  const full = 255 / Math.max(...sum);
  return `rgb(${sum.map((value) => Math.round(value * full)).join(' ')})`;
}

const known = new Map<string, string>();
let pen: CanvasRenderingContext2D | null = null;

/** Reads a loaded photo's glow. One small canvas is shared, and each photo is read once. */
export function photoColor(photo: HTMLImageElement): string | null {
  const src = photo.currentSrc;
  if (!photo.complete || !photo.naturalWidth) return null;
  const before = known.get(src);
  if (before) return before;
  if (!pen) {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = SIDE;
    pen = canvas.getContext('2d', { willReadFrequently: true });
  }
  if (!pen) return null;
  pen.drawImage(photo, 0, 0, SIDE, SIDE);
  const color = glowOf(pen.getImageData(0, 0, SIDE, SIDE).data);
  known.set(src, color);
  return color;
}
