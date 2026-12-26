import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { Link, type LinkProps } from 'react-router';
import { cx } from '../lib/cx';
import styles from './Button.module.css';

interface Look {
  variant?: 'primary' | 'secondary' | 'quiet' | 'danger' | 'stage';
  wide?: boolean;
  large?: boolean;
  icon?: ReactNode;
}

const classFor = ({ variant = 'primary', wide, large }: Look, extra?: string) =>
  cx(styles.button, styles[variant], wide && styles.wide, large && styles.large, extra);

type ButtonProps = Look & ButtonHTMLAttributes<HTMLButtonElement> & { busy?: boolean };

export function Button({ variant, wide, large, icon, busy, children, className, ...props }: ButtonProps) {
  return (
    <button
      type="button"
      {...props}
      disabled={props.disabled || busy}
      aria-busy={busy || undefined}
      className={classFor({ variant, wide, large }, className)}
    >
      {busy ? <span className={styles.spinner} aria-hidden /> : icon}
      <span>{children}</span>
    </button>
  );
}

export function LinkButton({ variant, wide, large, icon, children, className, ...props }: Look & LinkProps) {
  return (
    <Link {...props} className={classFor({ variant, wide, large }, className)}>
      {icon}
      <span>{children}</span>
    </Link>
  );
}
