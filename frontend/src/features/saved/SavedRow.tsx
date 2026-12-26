import { DishCard } from '../../components/DishCard';
import { Rail } from '../../components/Rail';
import { useSaved } from './useSaved';

/** The dishes behind the hearts. Not there at all until something is saved. */
export function SavedRow() {
  const { data } = useSaved();
  if (!data?.length) return null;
  return (
    <Rail id="saved" title="Your favourites">
      {data.map((dish) => (
        <DishCard key={dish.dish_id} dish={dish} />
      ))}
    </Rail>
  );
}
