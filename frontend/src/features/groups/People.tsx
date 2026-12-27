import { X } from 'lucide-react';
import { useState } from 'react';
import type { Group, GroupPerson } from '../../api/types';
import { QuantityStepper } from '../../components/QuantityStepper';
import { RollingNumber } from '../../components/RollingNumber';
import { rupees } from '../../lib/format';
import { Initial } from './Initial';
import styles from './Group.module.css';
import type { GroupActions } from './useGroup';

/** Who wants what, and each person's share. Without `actions` it is only for reading. */
export function People({ group, actions }: { group: Group; actions?: GroupActions }) {
  const [known] = useState(() => new Set(group.people.flatMap((person) => person.items.map((line) => line.line_id))));
  return (
    <ul className={styles.people}>
      {group.people.map((person, index) => (
        // Names can repeat, and nobody changes places.
        <li key={`${index}-${person.name}`}>
          <div className={styles.person}>
            <Initial name={person.name} index={index} />
            <p>
              <strong>{person.is_you ? 'You' : person.name}</strong>
              {person.is_host && <small>{group.state === 'ordered' ? 'Placed the order' : person.is_you ? 'You place the order' : 'Places the order'}</small>}
            </p>
            {person.items.length > 0 && (
              <b>
                <span className="visually-hidden">{person.is_you ? 'Your share: ' : 'Share: '}</span>
                <RollingNumber value={rupees(person.share)} />
              </b>
            )}
          </div>
          {person.items.length > 0 ? (
            <Dishes person={person} actions={actions} canRemove={group.is_host} known={known} />
          ) : (
            <p className={styles.choosing}>{person.is_you ? 'Pick something from the menu' : 'Still choosing'}</p>
          )}
        </li>
      ))}
    </ul>
  );
}

interface DishesProps {
  person: GroupPerson;
  actions?: GroupActions;
  canRemove: boolean;
  /** Lines that were there when the list opened, so only later ones light up. */
  known: Set<number>;
}

function Dishes({ person, actions, canRemove, known }: DishesProps) {
  return (
    <ul className={styles.dishes}>
      {person.items.map((line) => (
        <li key={line.line_id} data-new={!known.has(line.line_id) || undefined}>
          <p>
            {!(actions && person.is_you) && <strong>{line.quantity} × </strong>}
            {line.name}
            <small>{rupees(line.line_total)}</small>
          </p>
          {actions && person.is_you && (
            <QuantityStepper
              name={line.name}
              quantity={line.quantity}
              disabled={actions.busy}
              onChange={(quantity) => actions.setQuantity(line.dish_id, quantity)}
            />
          )}
          {actions && !person.is_you && canRemove && (
            <button
              type="button"
              className={styles.remove}
              disabled={actions.busy}
              onClick={() => actions.removeLine(line.line_id)}
              aria-label={`Take out ${line.name}, added by ${person.name}`}
            >
              <X aria-hidden size={18} />
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}
