import { Palette } from 'lucide-react';
import { useId } from 'react';
import { SEASONS } from './index';
import { useSeason } from './SeasonProvider';
import type { SeasonId } from './types';
import styles from './SeasonSwitcher.module.css';

export function SeasonSwitcher() {
  const { season, today, preview } = useSeason();
  const id = useId();
  return (
    <div className={styles.switcher}>
      <label htmlFor={id}>
        <Palette aria-hidden size={22} /> Preview a season
      </label>
      <select
        id={id}
        value={season.id}
        onChange={(event) => {
          const next = event.target.value as SeasonId;
          preview(next === today.id ? null : next);
        }}
      >
        {SEASONS.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
            {option.id === today.id ? ' (today)' : ''}
          </option>
        ))}
      </select>
    </div>
  );
}
