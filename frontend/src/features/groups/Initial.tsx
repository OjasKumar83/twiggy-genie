import styles from './Group.module.css';

const TINTS = 6;

/** A person's first letter on their colour. The colour follows their place in the group. */
export const Initial = ({ name, index }: { name: string; index: number }) => (
  <span className={styles.initial} data-tint={index % TINTS} aria-hidden>
    {[...name.trim()][0]?.toUpperCase()}
  </span>
);
