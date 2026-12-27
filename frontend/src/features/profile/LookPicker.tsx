import { ChoiceCard, ChoiceGrid } from '../../components/ChoiceCard';
import type { Theme } from '../../lib/theme';
import { switchTheme, useTheme } from '../room/switchTheme';
import styles from './Profile.module.css';

const LOOKS: { value: Theme; label: string; hint: string }[] = [
  { value: 'white', label: 'White', hint: 'Bright, with a hint of your food’s colour' },
  { value: 'colour', label: 'Colour', hint: 'Deep, in the full colour of your food' },
];

/** Kept in this browser and used at once, so there is nothing to save. */
export function LookPicker() {
  const theme = useTheme();
  return (
    <section className={styles.card} aria-labelledby="look">
      <h2 id="look">How Twiggy looks</h2>
      <ChoiceGrid legend="Look" hideLegend>
        {LOOKS.map(({ value, label, hint }) => (
          <ChoiceCard
            key={value}
            type="radio"
            name="look"
            value={value}
            label={label}
            hint={hint}
            checked={theme === value}
            onChange={() => switchTheme(value, document.querySelector(`input[name=look][value=${value}]`)!.closest('label')!)}
          />
        ))}
      </ChoiceGrid>
    </section>
  );
}
