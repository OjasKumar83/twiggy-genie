import { useRef } from 'react';
import { firstName } from '../../lib/format';
import { useEnter } from '../../lib/motion';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { SeasonSwitcher } from '../../seasons/SeasonSwitcher';
import { useUser } from '../auth/useSession';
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
      <SeasonDishes />
      <RestaurantList />
      <footer className={styles.footer}>
        <SeasonSwitcher />
      </footer>
    </div>
  );
}
