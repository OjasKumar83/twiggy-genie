import { Minus, Plus, Trash2 } from 'lucide-react';
import styles from './QuantityStepper.module.css';

interface StepperProps {
  name: string;
  quantity: number;
  disabled?: boolean;
  onChange: (quantity: number) => void;
}

export function QuantityStepper({ name, quantity, disabled, onChange }: StepperProps) {
  return (
    <div className={styles.stepper} role="group" aria-label={`Quantity of ${name}`}>
      <button
        type="button"
        disabled={disabled}
        onClick={() => onChange(quantity - 1)}
        aria-label={quantity === 1 ? `Remove ${name}` : `One less ${name}`}
      >
        {quantity === 1 ? <Trash2 aria-hidden size={20} /> : <Minus aria-hidden size={20} />}
        <small>{quantity === 1 ? 'Remove' : 'Less'}</small>
      </button>
      <output aria-live="polite">{quantity}</output>
      <button
        type="button"
        disabled={disabled || quantity >= 50}
        onClick={() => onChange(quantity + 1)}
        aria-label={`One more ${name}`}
      >
        <Plus aria-hidden size={20} />
        <small>More</small>
      </button>
    </div>
  );
}
