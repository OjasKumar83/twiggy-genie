import { useIsMutating, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router';
import { closeGroup, getGroup, listGroups, removeGroupLine, setGroupOffer, setGroupQuantity, startGroup } from '../../api/groups';
import { ApiError } from '../../api/http';
import type { Cart, Dish, Group } from '../../api/types';
import { useToast } from '../../components/Toast';
import { flyToCart } from '../../lib/flight';
import { friendlyError } from '../../lib/messages';
import { groupPath } from '../../lib/paths';
import { cartKey } from '../cart/useCart';
import { isActive } from '../orders/status';
import { room } from '../room/engine';
import { groupNews } from './group';

export const groupKey = (groupId: string) => ['group', groupId] as const;
const groupsKey = ['groups'] as const;

const WHILE_CHOOSING_MS = 5000;
const WHILE_COOKING_MS = 15_000;

/** How soon to look again. The browser stops looking while the tab is hidden. */
function lookAgainIn(group: Group | undefined): number | false {
  if (group?.state === 'open') return WHILE_CHOOSING_MS;
  if (group?.order_status && isActive({ status: group.order_status })) return WHILE_COOKING_MS;
  return false;
}

/** One group order, kept up to date while people add dishes. Says so when somebody else changes it. */
export function useGroup(groupId: string) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const changing = useIsMutating({ mutationKey: groupKey(groupId) }) > 0;
  return useQuery({
    queryKey: groupKey(groupId),
    queryFn: async ({ signal }) => {
      const before = queryClient.getQueryData<Group>(groupKey(groupId));
      const after = await getGroup(groupId, signal);
      const news = before && groupNews(before, after);
      if (news) toast(news);
      return after;
    },
    staleTime: 0,
    refetchInterval: (query) => !changing && lookAgainIn(query.state.data),
  });
}

/** Open groups the user hosts or has joined. */
export const useOpenGroups = (enabled = true) =>
  useQuery({ queryKey: groupsKey, queryFn: listGroups, staleTime: 0, enabled });

interface Change {
  /** The dish being changed, to show which button is busy. */
  dishId?: string;
  run: () => Promise<Group>;
}

export type GroupActions = ReturnType<typeof useGroupActions>;

/** Everything that changes a group. The server checks each dish against that person's diet and allergies. */
export function useGroupActions(groupId: string) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const key = groupKey(groupId);

  const change = useMutation({
    mutationKey: key,
    mutationFn: ({ run }: Change) => run(),
    // An answer already on its way would put the old dishes back.
    onMutate: () => queryClient.cancelQueries({ queryKey: key }),
    onSuccess: (group) => queryClient.setQueryData(key, group),
    onError: (error) => {
      toast(friendlyError(error), 'error');
      void queryClient.invalidateQueries({ queryKey: key });
    },
  });

  return {
    busy: change.isPending,
    changingDish: change.isPending ? change.variables.dishId : undefined,
    add: (dish: Dish, from: Element) => {
      // Found before the request, because the pressed button is gone once the dish is in.
      const card = from.closest('[data-dish]');
      change.mutate(
        { dishId: dish.dish_id, run: () => setGroupQuantity(groupId, dish.dish_id, 1) },
        {
          onSuccess: () => {
            if (card) room.drop(card);
            flyToCart(card, '[data-group-target]');
            toast(`Added ${dish.name} to the group order`, 'said');
          },
        },
      );
    },
    setQuantity: (dishId: string, quantity: number) =>
      change.mutate({ dishId, run: () => setGroupQuantity(groupId, dishId, quantity) }),
    // For the host only.
    removeLine: (lineId: number) => change.mutate({ run: () => removeGroupLine(groupId, lineId) }),
    setOffer: (apply: boolean, done: (total: number) => void) =>
      change.mutate({ run: () => setGroupOffer(groupId, apply) }, { onSuccess: (group) => done(group.total) }),
    close: () =>
      change.mutate({
        run: async () => {
          await closeGroup(groupId);
          return getGroup(groupId);
        },
      }),
  };
}

/** Starts a group order and opens its page. A cart from the same restaurant moves into it. */
export function useStartGroup(onStarted?: () => void) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const toast = useToast();

  const open = (group: Group) => {
    queryClient.setQueryData(groupKey(group.group_id), group);
    onStarted?.();
    void navigate(groupPath(group.group_id));
  };

  return useMutation({
    mutationFn: (restaurantId?: string) => startGroup(restaurantId),
    onSuccess: (group) => {
      const cart = queryClient.getQueryData<Cart>(cartKey);
      if (cart?.items.length && cart.restaurant_id === group.restaurant_id) toast('Your cart is now in the group order');
      void queryClient.invalidateQueries({ queryKey: cartKey });
      open(group);
    },
    onError: async (error) => {
      toast(friendlyError(error), 'error');
      // Only one can be open at a time, so take them to it: there it can be ordered or closed.
      if (!(error instanceof ApiError) || error.code !== 'GROUP_ALREADY_OPEN') return;
      const mine = (await listGroups().catch(() => [])).find((group) => group.is_host);
      if (mine) open(mine);
    },
  });
}
