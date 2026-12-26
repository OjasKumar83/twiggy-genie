import type { ReactNode } from 'react';
import { Link } from 'react-router';
import { Wordmark } from '../../components/Wordmark';
import { PATHS } from '../../lib/paths';
import { useSeason } from '../../seasons/SeasonProvider';
import { SeasonScene } from '../../seasons/scenes/SeasonScene';
import { SeasonSwitcher } from '../../seasons/SeasonSwitcher';
import styles from './Auth.module.css';

/** Form on one side, this season's picture on the other. */
export function AuthLayout({ children, compact }: { children: ReactNode; compact?: boolean }) {
  const { season } = useSeason();
  return (
    <div className={styles.screen} data-compact={compact || undefined}>
      <aside className={styles.art}>
        <SeasonScene className={styles.scene} />
        <p className={styles.greeting}>
          <strong>{season.greeting}</strong>
          <span>{season.tagline}</span>
        </p>
      </aside>
      <div className={styles.side}>
        <header className={styles.top}>
          <Link to={PATHS.welcome} aria-label="Twiggy start page">
            <Wordmark />
          </Link>
        </header>
        <main className={styles.main}>{children}</main>
        <footer className={styles.foot}>
          <SeasonSwitcher />
        </footer>
      </div>
    </div>
  );
}
