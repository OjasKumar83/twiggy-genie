import { ArrowLeft, ArrowRight } from 'lucide-react';
import { Children, type ReactNode, useEffect, useRef, useState } from 'react';
import styles from './Rail.module.css';

/** A row that scrolls sideways, with arrows for people without a trackpad. */
export function Rail({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  const list = useRef<HTMLUListElement>(null);
  const cards = Children.count(children);
  const [ends, setEnds] = useState({ start: true, end: true });

  useEffect(() => {
    const row = list.current;
    if (!row) return;
    const look = () =>
      setEnds({ start: row.scrollLeft < 8, end: row.scrollLeft + row.clientWidth > row.scrollWidth - 8 });
    look();
    const sizes = new ResizeObserver(look);
    sizes.observe(row);
    row.addEventListener('scroll', look, { passive: true });
    return () => {
      sizes.disconnect();
      row.removeEventListener('scroll', look);
    };
  }, [cards]);

  const go = (way: 1 | -1) => list.current?.scrollBy({ left: way * list.current.clientWidth * 0.8, behavior: 'smooth' });
  const fits = ends.start && ends.end;

  return (
    <section className={styles.section} aria-labelledby={`${id}-title`}>
      <div className={styles.head}>
        <h2 id={`${id}-title`}>{title}</h2>
        {!fits && (
          <div className={styles.arrows}>
            <button type="button" disabled={ends.start} onClick={() => go(-1)} aria-label={`${title}: back`}>
              <ArrowLeft aria-hidden size={20} />
            </button>
            <button type="button" disabled={ends.end} onClick={() => go(1)} aria-label={`${title}: more`}>
              <ArrowRight aria-hidden size={20} />
            </button>
          </div>
        )}
      </div>
      <ul ref={list} className={styles.row}>
        {children}
      </ul>
    </section>
  );
}
