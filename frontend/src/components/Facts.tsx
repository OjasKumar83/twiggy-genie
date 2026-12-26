/** Small icon-plus-words facts: rating, spice and time. */

import { Clock, Flame, Star } from 'lucide-react';
import { SPICE_LABELS } from '../lib/labels';
import styles from './Facts.module.css';

export const Rating = ({ value }: { value: number }) => (
  <span className={styles.fact}>
    <Star aria-hidden size={18} className={styles.star} />
    {value.toFixed(1)} <span>rating</span>
  </span>
);

export const Spice = ({ level }: { level: number }) => (
  <span className={styles.fact}>
    <Flame aria-hidden size={18} className={level > 2 ? styles.hot : undefined} />
    {SPICE_LABELS[level] ?? 'Spicy'}
  </span>
);

export const ArrivesIn = ({ minutes, from }: { minutes: number; from?: boolean }) => (
  <span className={styles.fact}>
    <Clock aria-hidden size={18} />
    {from ? 'From' : 'About'} {minutes} min
  </span>
);
