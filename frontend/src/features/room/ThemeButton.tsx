import { Moon, Sun } from 'lucide-react';
import { switchTheme, useTheme } from './switchTheme';
import styles from './ThemeButton.module.css';

/** One press between the colour look and the white one. */
export function ThemeButton() {
  const white = useTheme() === 'white';
  const label = white ? 'Switch to the colour look' : 'Switch to the white look';
  return (
    <button type="button" className={styles.button} aria-label={label} title={label} onClick={(event) => switchTheme(white ? 'colour' : 'white', event.currentTarget)}>
      {white ? <Moon aria-hidden size={20} /> : <Sun aria-hidden size={20} />}
    </button>
  );
}
