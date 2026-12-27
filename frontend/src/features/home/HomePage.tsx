import { Link } from 'react-router';
import { firstName } from '../../lib/format';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useUser } from '../auth/useSession';
import { Backdrop } from '../room/Backdrop';
import { SavedRow } from '../saved/SavedRow';
import { Hero } from './Hero';
import styles from './Home.module.css';
import { MealDishes } from './MealDishes';
import { RestaurantList } from './RestaurantList';

export function HomePage() {
  useDocumentTitle('Home');
  const user = useUser();

  return (
    <>
      <Hero name={firstName(user.name)} />
      <div className={`wrap ${styles.sheet}`}>
        <Backdrop />
        <SavedRow />
        <MealDishes />
        <RestaurantList />
        <footer className={styles.footer}>
          <Link to={PATHS.credits}>Photo credits</Link>
        </footer>
      </div>
    </>
  );
}
