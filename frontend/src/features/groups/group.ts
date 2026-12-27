import type { Group } from '../../api/types';
import { firstName, plural } from '../../lib/format';
import type { Basket } from '../cart/useCart';

/** Everybody's dishes together, the way they appear on the bill. */
export function groupBasket({ people, total }: Group): Basket {
  const counts = new Map<string, number>();
  for (const line of people.flatMap((person) => person.items)) {
    counts.set(line.dish_id, (counts.get(line.dish_id) ?? 0) + line.quantity);
  }
  return { total, items: Array.from(counts, ([dish_id, quantity]) => ({ dish_id, quantity })) };
}

export const dishCount = (group: Group) => groupBasket(group).items.reduce((sum, line) => sum + line.quantity, 0);

export const myQuantity = (group: Group, dishId: string) =>
  group.people.find((person) => person.is_you)?.items.find((line) => line.dish_id === dishId)?.quantity ?? 0;

/** What other people did between two looks at the group, in one short sentence. */
export function groupNews(before: Group, after: Group): string | null {
  if (before.state !== 'open' || after.state !== 'open') return null;
  const lines = (group: Group) => group.people.flatMap((person) => person.items.map((line) => ({ person, line })));
  const old = new Map(lines(before).map(({ line }) => [line.line_id, line.quantity]));
  const left = new Set(lines(after).map(({ line }) => line.line_id));

  // Only the host can take out somebody else's dish, and its owner should hear about it first.
  const taken = lines(before).find(({ person, line }) => person.is_you && !person.is_host && !left.has(line.line_id));
  if (taken) return `${firstName(after.host_name)} took out your ${taken.line.name}`;

  const added = lines(after).filter(({ person, line }) => !person.is_you && line.quantity > (old.get(line.line_id) ?? 0));
  const [first] = added;
  if (!first) return null;
  const more = added.length - 1;
  return `${firstName(first.person.name)} added ${first.line.name}${more ? `, and ${plural(more, 'more dish', 'more dishes')} came in` : ''}`;
}
