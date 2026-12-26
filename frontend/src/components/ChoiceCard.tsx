import { Check } from 'lucide-react';
import type { ReactNode } from 'react';
import styles from './ChoiceCard.module.css';

interface ChoiceProps {
  type: 'radio' | 'checkbox';
  name: string;
  value: string;
  label: string;
  hint?: string;
  mark?: ReactNode;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function ChoiceCard({ type, name, value, label, hint, mark, checked, onChange }: ChoiceProps) {
  return (
    <label className={styles.card}>
      <input
        type={type}
        name={name}
        value={value}
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="visually-hidden"
      />
      <span className={styles.tick} data-shape={type} aria-hidden>
        <Check size={18} strokeWidth={3.5} />
      </span>
      {mark}
      <span className={styles.text}>
        <span className={styles.label}>{label}</span>
        {hint && <span className={styles.hint}>{hint}</span>}
      </span>
    </label>
  );
}

export function ChoiceGrid({ legend, hideLegend, children }: { legend: string; hideLegend?: boolean; children: ReactNode }) {
  return (
    <fieldset className={styles.fieldset}>
      <legend className={hideLegend ? 'visually-hidden' : styles.legend}>{legend}</legend>
      <div className={styles.grid}>{children}</div>
    </fieldset>
  );
}
