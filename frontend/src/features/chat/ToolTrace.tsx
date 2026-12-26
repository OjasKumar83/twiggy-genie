import { Check, Info } from 'lucide-react';
import type { ToolStep } from './chatReducer';
import styles from './Chat.module.css';

/** What Genie is doing, in plain words, so nothing happens out of sight. */
export function ToolTrace({ steps }: { steps: ToolStep[] }) {
  return (
    <ul className={styles.trace} aria-label="What Genie did">
      {steps.map((step) => (
        <li key={step.id} data-ok={step.ok}>
          <span className={styles.mark} aria-hidden>
            {step.ok === undefined ? <span className={styles.spin} /> : step.ok ? <Check size={16} strokeWidth={3.5} /> : <Info size={16} strokeWidth={3} />}
          </span>
          <span>
            {step.label}
            {step.summary && <span className={styles.summary}>: {step.summary}</span>}
            <span className="visually-hidden">
              {step.ok === undefined ? ' (working)' : step.ok ? ' (done)' : ' (not done)'}
            </span>
          </span>
        </li>
      ))}
    </ul>
  );
}
