/** Loading, empty and error views, each saying what is going on and what to do. */

import { TriangleAlert } from 'lucide-react';
import type { ReactNode } from 'react';
import { friendlyError } from '../lib/messages';
import { Button } from './Button';
import { EmptyPlate } from './Plate';
import styles from './States.module.css';

export function Loading({ label, cards = 0 }: { label: string; cards?: number }) {
  return (
    <div role="status" className={styles.loading}>
      <p>
        <span className={styles.pan} aria-hidden />
        {label}
      </p>
      {cards > 0 && (
        <div className={styles.skeletons} aria-hidden>
          {Array.from({ length: cards }, (_, i) => (
            <span key={i} />
          ))}
        </div>
      )}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  return (
    <div role="alert" className={styles.state}>
      <TriangleAlert aria-hidden size={36} className={styles.warn} />
      <p>{friendlyError(error)}</p>
      {onRetry && <Button onClick={onRetry}>Try again</Button>}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className={styles.state}>
      <EmptyPlate className={styles.plate} />
      <h2>{title}</h2>
      {children}
    </div>
  );
}

export function Notice({ tone = 'info', icon, children }: { tone?: 'info' | 'warn' | 'error' | 'success'; icon?: ReactNode; children: ReactNode }) {
  return (
    <div className={styles.notice} data-tone={tone} role={tone === 'error' ? 'alert' : undefined}>
      {icon ?? <TriangleAlert aria-hidden size={22} />}
      <div>{children}</div>
    </div>
  );
}
