import { GRID } from './swirl';

/** How far a spot can be pushed, and how many seconds it takes to flow most of the way back. */
const FURTHEST = 1;
const FLOW_BACK = 2.2;

/** Remembers, for a coarse grid over the screen, how far each spot has been stirred sideways and up. */
export function createStir() {
  const { across, down } = GRID;
  const push = new Float32Array(across * down * 2);
  const bytes = new Uint8Array(across * down * 4);

  /** Calls back for each spot near x, y (0 to 1, from the bottom left) with its place and how close it is. */
  const around = (x: number, y: number, reach: number, visit: (at: number, dx: number, dy: number, near: number) => void) => {
    for (let row = 0; row < down; row++) {
      for (let column = 0; column < across; column++) {
        const dx = (column + 0.5) / across - x;
        const dy = (((row + 0.5) / down - y) * down) / across;
        const near = Math.exp(-(dx * dx + dy * dy) / (reach * reach));
        if (near > 0.01) visit((row * across + column) * 2, dx, dy, near);
      }
    }
  };

  const clamp = (value: number) => Math.max(-FURTHEST, Math.min(FURTHEST, value));

  return {
    /** A spoon drawn through the pot: what is near moves along with it. */
    drag(x: number, y: number, moveX: number, moveY: number) {
      around(x, y, 0.09, (at, _dx, _dy, near) => {
        push[at] = clamp(push[at]! + moveX * near * 2.4);
        push[at + 1] = clamp(push[at + 1]! + moveY * near * 2.4);
      });
    },
    /** Something dropped in: everything near moves outwards. */
    drop(x: number, y: number) {
      around(x, y, 0.16, (at, dx, dy, near) => {
        push[at] = clamp(push[at]! + dx * near * 7);
        push[at + 1] = clamp(push[at + 1]! + dy * near * 7);
      });
    },
    /** Lets everything flow back. False once it is still. */
    settle(seconds: number): boolean {
      const keep = Math.exp(-seconds / FLOW_BACK);
      let most = 0;
      for (let i = 0; i < push.length; i++) {
        push[i]! *= keep;
        most = Math.max(most, Math.abs(push[i]!));
      }
      return most > 0.01;
    },
    /** The grid as a tiny picture, which is how a graphics chip takes it. */
    picture(): Uint8Array {
      for (let i = 0; i < across * down; i++) {
        bytes[i * 4] = Math.round((push[i * 2]! / FURTHEST) * 127.5 + 127.5);
        bytes[i * 4 + 1] = Math.round((push[i * 2 + 1]! / FURTHEST) * 127.5 + 127.5);
      }
      return bytes;
    },
  };
}
