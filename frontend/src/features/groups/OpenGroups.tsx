import { UsersRound } from 'lucide-react';
import type { Group } from '../../api/types';
import { LinkButton } from '../../components/Button';
import { firstName, plural, rupees } from '../../lib/format';
import { groupPath } from '../../lib/paths';
import orders from '../orders/Orders.module.css';
import styles from './Group.module.css';
import { Initial } from './Initial';
import { useOpenGroups } from './useGroup';

/** The way back to a group order that has not been placed yet. */
export function OpenGroups() {
  const { data: groups } = useOpenGroups();
  if (!groups?.length) return null;
  return (
    <ul className={orders.list}>
      {groups.map((group) => (
        <li key={group.group_id} className={orders.row}>
          <Faces people={group.people} />
          <div className={orders.about}>
            <p className={orders.badge}>
              <UsersRound aria-hidden size={16} /> Group order, still open
            </p>
            <h2>{group.restaurant_name}</h2>
            <p className={orders.soft}>
              {group.is_host ? 'You started it' : `${firstName(group.host_name)} started it`} ·{' '}
              {plural(group.people.length, 'person', 'people')} · {rupees(group.total)}
            </p>
          </div>
          <LinkButton to={groupPath(group.group_id)}>Open</LinkButton>
        </li>
      ))}
    </ul>
  );
}

const Faces = ({ people }: Pick<Group, 'people'>) => (
  <span className={styles.faces} aria-hidden>
    {people.slice(0, 3).map((person, index) => (
      <Initial key={`${index}-${person.name}`} name={person.name} index={index} />
    ))}
  </span>
);
