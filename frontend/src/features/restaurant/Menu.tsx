import { Info, ShieldCheck } from 'lucide-react';
import type { MenuResult } from '../../api/types';
import { Notice } from '../../components/States';
import { plural } from '../../lib/format';
import { friendlyNotes } from '../../lib/messages';
import { DishGroupCard, type MenuBasket } from './DishGroupCard';
import { arrangeMenu, type DishGroup } from './groupDishes';
import styles from './Restaurant.module.css';

/** What was left out of this menu for the user's diet and allergies, and what could not be checked. */
export function MenuNotes({ menu: { hidden_unsafe_dishes: hidden, note } }: { menu: MenuResult }) {
  return (
    <>
      {hidden > 0 && (
        <Notice tone="success" icon={<ShieldCheck aria-hidden size={22} />}>
          We hid {plural(hidden, 'dish', 'dishes')} that {hidden === 1 ? 'doesn’t' : 'don’t'} fit your diet or allergies.
        </Notice>
      )}
      {friendlyNotes(note).map((text) => (
        <Notice key={text} icon={<Info aria-hidden size={22} />}>
          {text}
        </Notice>
      ))}
    </>
  );
}

interface Props {
  menu: MenuResult;
  /** Dish names to show first. */
  searched?: string[];
  basket: MenuBasket;
}

export function Menu({ menu, searched, basket }: Props) {
  const { title, picked, rest } = arrangeMenu(menu.dishes, searched);

  const section = (heading: string, list: DishGroup[]) => (
    <section>
      <h2 className={styles.sectionTitle}>{heading}</h2>
      <ul className={styles.groups} data-single={list.length === 1 || undefined}>
        {list.map((group) => (
          <DishGroupCard key={group.name} group={group} restaurant={menu.restaurant} basket={basket} />
        ))}
      </ul>
    </section>
  );

  return (
    <div className={styles.menu}>
      {!menu.dishes.length && <p>Nothing on this menu fits your diet and allergies.</p>}
      {picked.length > 0 && section(title, picked)}
      {rest.length > 0 && section(picked.length ? 'Rest of the menu' : 'Full menu', rest)}
    </div>
  );
}
