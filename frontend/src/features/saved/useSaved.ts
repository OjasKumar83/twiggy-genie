import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { getSaved, saveDish, unsaveDish } from '../../api/saved';
import type { SavedDish } from '../../api/types';
import { useToast } from '../../components/Toast';
import { friendlyError } from '../../lib/messages';
import { useUser } from '../auth/useSession';
import { withSaved } from './savedList';

const useSavedKey = () => ['saved', useUser().city] as const;

export function useSaved() {
  return useQuery({ queryKey: useSavedKey(), queryFn: getSaved });
}

/** The heart for one dish: changes at once, and goes back if the server says no. */
export function useHeart(item: SavedDish) {
  const key = useSavedKey();
  const queryClient = useQueryClient();
  const toast = useToast();
  const { data } = useSaved();
  const saved = data?.some((dish) => dish.dish_id === item.dish_id) ?? false;
  const show = (on: boolean) =>
    queryClient.setQueryData<SavedDish[]>(key, (list) => withSaved(list ?? [], item, on));

  const change = useMutation({
    mutationKey: ['saved'],
    // Presses on one dish reach the server in the order they were made.
    scope: { id: `saved-${item.dish_id}` },
    mutationFn: (on: boolean) => (on ? saveDish : unsaveDish)(item.dish_id),
    onMutate: async (on) => {
      await queryClient.cancelQueries({ queryKey: key });
      show(on);
    },
    onError: (error, on) => {
      show(!on);
      toast(friendlyError(error), 'error');
    },
    onSettled: () => {
      // Reload only after the last press has been answered, so hearts do not flicker back.
      if (queryClient.isMutating({ mutationKey: ['saved'] }) === 1) {
        void queryClient.invalidateQueries({ queryKey: key });
      }
    },
  });

  return { saved, toggle: () => change.mutate(!saved) };
}
