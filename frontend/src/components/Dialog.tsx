import { X } from 'lucide-react';
import { type ReactNode, useId } from 'react';
import { cx } from '../lib/cx';
import styles from './Dialog.module.css';
import { useModal } from './useModal';

interface DialogProps {
  open: boolean;
  onClose: () => void;
  title: string;
  /** A drawer sits on the right on wide screens and rises from the bottom on phones. */
  variant?: 'modal' | 'drawer';
  children: ReactNode;
}

export function Dialog({ open, onClose, title, variant = 'modal', children }: DialogProps) {
  const ref = useModal(open);
  const titleId = useId();

  return (
    <dialog
      ref={ref}
      className={cx(styles.dialog, styles[variant])}
      aria-labelledby={titleId}
      onClose={() => open && onClose()}
      onClick={(event) => event.target === ref.current && onClose()}
    >
      {open && (
        <div className={styles.body}>
          <header className={styles.header}>
            <h2 id={titleId}>{title}</h2>
            <button type="button" className={styles.close} onClick={onClose} aria-label="Close">
              <X aria-hidden size={20} />
            </button>
          </header>
          <div className={styles.content}>{children}</div>
        </div>
      )}
    </dialog>
  );
}
