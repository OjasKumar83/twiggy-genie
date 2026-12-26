import type { GenieMemory } from '../../api/chat';
import { rupees } from '../../lib/format';
import styles from './Chat.module.css';

/** Shows what Genie keeps in mind, so a limit or an allergy is never a hidden reason for its choices. */
export function GenieRemembers({ memory }: { memory: GenieMemory }) {
  const facts = [
    ...(memory.limit === null ? [] : [`Under ${rupees(memory.limit)}`]),
    ...memory.avoid.map((allergen) => `No ${allergen.replaceAll('_', ' ')}`),
    ...memory.notes,
  ];
  if (!facts.length) return null;
  return (
    <ul className={styles.remembers} aria-label="Genie remembers">
      {facts.map((fact) => (
        <li key={fact}>{fact}</li>
      ))}
    </ul>
  );
}
