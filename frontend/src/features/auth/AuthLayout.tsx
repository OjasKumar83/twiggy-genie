import { Pause, Play } from 'lucide-react';
import { type ReactNode, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router';
import { Wordmark } from '../../components/Wordmark';
import { MOTION_OK } from '../../lib/motion';
import { PATHS } from '../../lib/paths';
import { toneFor } from '../../lib/plates';
import { useMediaQuery } from '../../lib/useMediaQuery';
import { Backdrop } from '../room/Backdrop';
import { ThemeButton } from '../room/ThemeButton';
import { PlateTable, type TableHandle } from '../table/PlateTable';
import { Stage } from '../table/Stage';
import styles from './Auth.module.css';

const SHOW = ['Veg Thali', 'Paneer Butter Masala', 'Egg Biryani', 'Idli Sambar', 'Masala Dosa', 'Rasmalai', 'Pav Bhaji', 'Kadai Paneer'];
const ROOM = { above: 32, below: 150 };
const EVERY_MS = 3800;

/** Form on one side, the turning table on the other. */
export function AuthLayout({ children, compact }: { children: ReactNode; compact?: boolean }) {
  const table = useRef<TableHandle>(null);
  const [front, setFront] = useState(0);
  const lively = useMediaQuery(MOTION_OK);
  const [paused, setPaused] = useState(false);
  const turning = lively && !paused;

  useEffect(() => {
    if (!turning) return;
    const timer = window.setInterval(() => {
      if (!document.hidden) table.current?.turn(1);
    }, EVERY_MS);
    return () => window.clearInterval(timer);
  }, [turning]);

  return (
    <div className={styles.screen} data-compact={compact || undefined}>
      <Stage tone={toneFor(SHOW[front]!)} className={styles.art}>
        <PlateTable ref={table} dishes={SHOW} onFront={setFront} room={ROOM} />
        <p className={styles.dish} key={front} aria-hidden>
          {SHOW[front]}
        </p>
        {lively && (
          <button type="button" className={styles.pause} onClick={() => setPaused(!paused)} aria-label={paused ? 'Turn the table' : 'Stop the table turning'}>
            {paused ? <Play aria-hidden size={18} /> : <Pause aria-hidden size={18} />}
          </button>
        )}
      </Stage>
      <div className={styles.side}>
        <Backdrop />
        <header className={styles.top}>
          <Link to={PATHS.welcome} aria-label="Twiggy start page">
            <Wordmark />
          </Link>
          <ThemeButton />
        </header>
        <main className={styles.main}>{children}</main>
      </div>
    </div>
  );
}
