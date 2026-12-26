import { useRef } from 'react';
import { Link } from 'react-router';
import { firstName } from '../../lib/format';
import { useEnter } from '../../lib/motion';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { SeasonSwitcher } from '../../seasons/SeasonSwitcher';
import { useUser } from '../auth/useSession';
import { SavedRow } from '../saved/SavedRow';
import { Hero } from './Hero';
import styles from './Home.module.css';
import { RestaurantList } from './RestaurantList';
import { SeasonDishes } from './SeasonDishes';

export function HomePage() {
  useDocumentTitle('Home');
  const user = useUser();
  const ref = useRef<HTMLDivElement>(null);
  useEnter(ref);

  return (
    <div ref={ref} className={styles.page}>
      <Hero name={firstName(user.name)} />
      <SavedRow />
      <SeasonDishes />
      <RestaurantList />
      <footer className={styles.footer}>
        <SeasonSwitcher />
        <Link to={PATHS.credits}>Photo credits</Link>
      </footer>
    </div>
  );
}
