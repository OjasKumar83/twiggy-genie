import { DishCard } from '../../components/DishCard';
import { Rail } from '../../components/Rail';
import { Loading } from '../../components/States';
import { mealAt } from '../../lib/meals';
import { hasPlate } from '../../lib/plates';
import { asSaved } from '../saved/HeartButton';
import { pickDishes, popularNames } from './picks';
import { useKitchens } from './useKitchens';

const IN_ROW = 8;
const FEW = 4;

/** Dishes for this hour. Those with a plate are on the table above already, so they come last. */
export function MealDishes() {
  const { data: kitchens, isPending } = useKitchens();
  if (isPending) return <Loading label="Finding dishes near you…" cards={4} />;
  // The list of kitchens below says what went wrong.
  if (!kitchens) return null;

  const meal = mealAt();
  let title = meal.title;
  let picks = pickDishes([...meal.dishes.filter((name) => !hasPlate(name)), ...meal.dishes.filter(hasPlate)], kitchens, IN_ROW);
  if (picks.length < FEW) {
    // A strict diet can leave little for one meal, so the row says honestly that it is something else.
    title = 'Popular near you';
    picks = pickDishes(popularNames(kitchens), kitchens, IN_ROW);
  }
  if (!picks.length) return null;

  return (
    <Rail id="meal" title={title}>
      {picks.map(({ name, dish, restaurant }) => (
        <DishCard key={name} dish={asSaved(dish, restaurant)} />
      ))}
    </Rail>
  );
}
