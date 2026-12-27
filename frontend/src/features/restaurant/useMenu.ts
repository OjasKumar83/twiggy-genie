import { useQuery } from '@tanstack/react-query';
import { getMenu } from '../../api/restaurants';

/** One kitchen's dishes that suit the user. */
export const useMenu = (restaurantId: string, enabled = true) =>
  useQuery({
    queryKey: ['menu', restaurantId],
    queryFn: () => getMenu(restaurantId),
    staleTime: 5 * 60_000,
    enabled,
  });
