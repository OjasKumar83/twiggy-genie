import { useQuery } from '@tanstack/react-query';
import { searchRestaurants } from '../../api/restaurants';
import { useUser } from '../auth/useSession';

/**
 * Every kitchen in the user's city with its best dishes. The table, the dish row and the list of kitchens
 * are all drawn from this one answer, so opening the home screen costs the server a single search.
 */
export function useKitchens() {
  const { city } = useUser();
  return useQuery({
    queryKey: ['search', city, '', 'all'],
    queryFn: ({ signal }) => searchRestaurants({ limit: 100, include_closed: true }, signal),
    // Menus change rarely, and the server checks every dish again when it is added.
    staleTime: 5 * 60_000,
    select: (result) => result.restaurants,
  });
}
