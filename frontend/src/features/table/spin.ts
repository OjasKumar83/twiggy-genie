/** The arithmetic of the turning table. `pos` is which plate is in front, and may be between two. */

const STEP = 40; // degrees between two plates

/** Keeps any whole number of turns within the list. */
export const plateAt = (pos: number, count: number) => ((Math.round(pos) % count) + count) % count;

/** How many places plate `index` is from the front, the short way round. */
export function placesFromFront(index: number, pos: number, count: number): number {
  const offset = (((index - pos) % count) + count) % count;
  return offset > count / 2 ? offset - count : offset;
}

/** Space to keep clear above and below the front plate on narrow stages. */
export interface Room {
  above: number;
  below: number;
}

/** On the home screen: the top bar, then the dish's name and buttons. */
export const HOME_ROOM: Room = { above: 76, below: 392 };

interface Geometry {
  /** Plate size in front, and where its centre is. */
  size: number;
  x: number;
  y: number;
  radius: number;
  /** Wide screens turn the table like a wheel at the side; phones see its near edge. */
  side: boolean;
}

export function geometryFor(width: number, height: number, room = HOME_ROOM): Geometry {
  const side = width >= 900;
  const size = side ? Math.min(height * 0.68, width * 0.43) : Math.min(width * 0.78, Math.max(height - room.above - room.below, 150));
  return {
    size,
    side,
    radius: size * 1.32,
    x: side ? width * 0.71 : width / 2,
    y: side ? height * 0.52 : room.above + size / 2,
  };
}

/** Where a plate goes when it is `places` away from the front. */
export function placePlate(places: number, count: number, g: Geometry) {
  const angle = (places * STEP * Math.PI) / 180;
  const along = g.radius * Math.sin(angle);
  const away = g.radius * (1 - Math.cos(angle));
  const near = Math.min(Math.abs(places), 1);
  return {
    x: g.side ? g.x + away : g.x + along,
    y: g.side ? g.y + along : g.y + away,
    scale: 1 - 0.38 * near,
    turn: places * STEP * (g.side ? -1 : 1) * 1.5,
    // Plates change ends out of sight, so they fade before that happens.
    opacity: Math.max(0, Math.min(1, (Math.max(count / 2, 1.5) - Math.abs(places)) * 2)),
  };
}
