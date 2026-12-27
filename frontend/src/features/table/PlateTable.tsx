import { type PointerEvent, type Ref, useCallback, useEffect, useImperativeHandle, useLayoutEffect, useRef } from 'react';
import { EmptyPlate } from '../../components/Plate';
import { gsap, MOTION_OK } from '../../lib/motion';
import { plateImage } from '../../lib/plates';
import styles from './PlateTable.module.css';
import { geometryFor, HOME_ROOM, placePlate, placesFromFront, plateAt, type Room } from './spin';

export interface TableHandle {
  /** Turns the table by this many plates. */
  turn: (by: number) => void;
}

interface Props {
  /** Dish names. While they load, empty plates are laid. */
  dishes: string[] | null;
  onFront: (index: number) => void;
  room?: Room;
  ref?: Ref<TableHandle>;
}

const EMPTY = Array.from({ length: 8 }, (_, i) => `empty-${i}`);
const calm = () => !window.matchMedia(MOTION_OK).matches;

/**
 * A table of plates you turn by dragging, flicking or tapping. It is a picture: the same dishes and the
 * buttons that turn it are ordinary controls beside it, so it is hidden from screen readers.
 */
export function PlateTable({ dishes, onFront, room = HOME_ROOM, ref }: Props) {
  const plates = dishes ?? EMPTY;
  const count = plates.length;
  const box = useRef<HTMLDivElement>(null);
  const state = useRef({ pos: 0, front: 0 });
  const drag = useRef<{ x: number; y: number; from: number; at: number; time: number; speed: number; moved: boolean } | null>(null);
  const geometry = useRef(geometryFor(1200, 800));
  const tell = useRef(onFront);
  useLayoutEffect(() => {
    tell.current = onFront;
  });

  const draw = useCallback(() => {
    const root = box.current;
    if (!root) return;
    const g = geometry.current;
    const { pos } = state.current;
    root.querySelectorAll<HTMLElement>('[data-plate]').forEach((plate, index) => {
      const places = placesFromFront(index, pos, count);
      const at = placePlate(places, count, g);
      plate.style.transform = `translate3d(${at.x - g.size / 2}px, ${at.y - g.size / 2}px, 0) scale(${at.scale})`;
      plate.style.setProperty('--turn', `${at.turn}deg`);
      plate.style.opacity = String(at.opacity);
      plate.style.zIndex = String(20 - Math.round(Math.abs(places) * 2));
      plate.style.visibility = at.opacity ? 'visible' : 'hidden';
      plate.toggleAttribute('data-front', Math.abs(places) < 0.5);
    });
    root.style.setProperty('--grain', `${pos * -14}deg`);
    const front = plateAt(pos, count);
    if (front !== state.current.front) {
      state.current.front = front;
      tell.current(front);
    }
  }, [count]);

  const glideTo = useCallback((pos: number, duration = 0.95) => {
    gsap.killTweensOf(state.current);
    if (calm()) {
      state.current.pos = pos;
      draw();
      return;
    }
    gsap.to(state.current, { pos, duration, ease: 'power3.out', onUpdate: draw });
  }, [draw]);

  useImperativeHandle(ref, () => ({ turn: (by) => glideTo(Math.round(state.current.pos) + by) }), [glideTo]);

  useLayoutEffect(() => {
    const root = box.current;
    if (!root) return;
    const measure = () => {
      geometry.current = geometryFor(root.clientWidth, root.clientHeight, room);
      const { size, x, y, radius, side } = geometry.current;
      root.style.setProperty('--size', `${size}px`);
      // The table top: a disc centred where the plates turn around.
      root.style.setProperty('--disc', `${(radius + size * 0.42) * 2}px`);
      root.style.setProperty('--disc-x', `${side ? x + radius : x}px`);
      root.style.setProperty('--disc-y', `${side ? y : y + radius}px`);
      draw();
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(root);
    return () => observer.disconnect();
  }, [draw, room]);

  // New dishes are new elements, so they need placing even when their number stays the same.
  const names = plates.join();
  useLayoutEffect(draw, [draw, names]);

  // The food arrives with one turn of the table.
  const laid = dishes !== null;
  useEffect(() => {
    const own = state.current;
    if (laid && !calm()) {
      own.pos = -2;
      own.front = plateAt(-2, count);
      glideTo(0, 1.5);
    }
    return () => gsap.killTweensOf(own);
  }, [laid, count, glideTo]);

  const spacing = () => geometry.current.size * 0.85;

  function down(event: PointerEvent) {
    if (event.button !== 0 || !laid) return;
    gsap.killTweensOf(state.current);
    drag.current = { x: event.clientX, y: event.clientY, from: state.current.pos, at: state.current.pos, time: event.timeStamp, speed: 0, moved: false };
  }

  function move(event: PointerEvent) {
    const held = drag.current;
    if (!held) return;
    const dx = event.clientX - held.x;
    const dy = event.clientY - held.y;
    // A wheel at the side follows the hand up and down as well as across.
    const pull = geometry.current.side && event.pointerType === 'mouse' && Math.abs(dy) > Math.abs(dx) ? dy : dx;
    if (!held.moved) {
      if (Math.abs(pull) < 6) return;
      held.moved = true;
      box.current?.setPointerCapture(event.pointerId);
      box.current?.setAttribute('data-held', '');
    }
    const pos = held.from - pull / spacing();
    const elapsed = Math.max(event.timeStamp - held.time, 1);
    held.speed = held.speed * 0.6 + ((pos - held.at) / elapsed) * 0.4;
    held.at = pos;
    held.time = event.timeStamp;
    state.current.pos = pos;
    draw();
  }

  function up(event: PointerEvent) {
    const held = drag.current;
    drag.current = null;
    box.current?.removeAttribute('data-held');
    if (!held) return;
    if (held.moved) {
      const still = event.timeStamp - held.time > 90;
      const flick = still ? 0 : Math.max(-3, Math.min(3, held.speed * 260));
      glideTo(Math.round(state.current.pos + flick));
      return;
    }
    const plate = (event.target as Element).closest<HTMLElement>('[data-plate]');
    const tapped = plate ? placesFromFront(Number(plate.dataset.plate), state.current.pos, count) : 0;
    glideTo(Math.round(state.current.pos + tapped));
  }

  return (
    <div
      ref={box}
      className={styles.table}
      aria-hidden
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
    >
      <span className={styles.disc} />
      {plates.map((name, index) => (
        <span key={name} data-plate={index} className={styles.plate}>
          {dishes ? <img src={plateImage(name)} alt="" draggable={false} decoding="async" /> : <EmptyPlate />}
        </span>
      ))}
    </div>
  );
}
