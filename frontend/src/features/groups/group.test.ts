import { describe, expect, it } from 'vitest';
import type { Group, GroupLine, GroupPerson } from '../../api/types';
import { cartSignature } from '../cart/useCart';
import { dishCount, groupBasket, groupNews, myQuantity } from './group';

const line = (line_id: number, name: string, quantity = 1) => ({ line_id, dish_id: name, name, quantity }) as GroupLine;
const person = (name: string, items: GroupLine[], who: Partial<GroupPerson> = {}) =>
  ({ name, items, is_you: false, is_host: false, ...who }) as GroupPerson;
const group = (people: GroupPerson[], more: Partial<Group> = {}) =>
  ({ state: 'open', host_name: 'Asha Rao', total: 100, people, ...more }) as Group;

const asha = person('Asha Rao', [line(1, 'Dosa')], { is_host: true });
const me = person('Ravi Iyer', [line(2, 'Dosa', 2), line(3, 'Idli')], { is_you: true });

describe('groupBasket', () => {
  it('adds up the same dish for different people', () => {
    expect(groupBasket(group([asha, me])).items).toEqual([{ dish_id: 'Dosa', quantity: 3 }, { dish_id: 'Idli', quantity: 1 }]);
    expect(dishCount(group([asha, me]))).toBe(4);
  });

  it('matches the bill whatever order the dishes are in', () => {
    const bill = { total: 100, items: [{ dish_id: 'Idli', quantity: 1 }, { dish_id: 'Dosa', quantity: 3 }] };
    expect(cartSignature(groupBasket(group([asha, me])))).toBe(cartSignature(bill));
  });
});

it('myQuantity only counts my own dishes', () => {
  expect(myQuantity(group([asha, me]), 'Dosa')).toBe(2);
  expect(myQuantity(group([asha]), 'Dosa')).toBe(0);
});

describe('groupNews', () => {
  const before = group([asha, me]);

  it('says who added what', () => {
    const meera = person('Meera Shah', [line(4, 'Vada'), line(5, 'Chai')]);
    expect(groupNews(before, group([asha, me, person('Meera Shah', [line(4, 'Vada')])]))).toBe('Meera added Vada');
    expect(groupNews(before, group([asha, me, meera]))).toBe('Meera added Vada, and 1 more dish came in');
  });

  it('tells me when the host takes out my dish', () => {
    expect(groupNews(before, group([asha, { ...me, items: [line(2, 'Dosa', 2)] }]))).toBe('Asha took out your Idli');
  });

  it('stays quiet about my own additions, removals by others, and a group that has ended', () => {
    expect(groupNews(before, group([asha, { ...me, items: [...me.items, line(6, 'Vada')] }]))).toBeNull();
    expect(groupNews(before, group([{ ...asha, items: [] }, me]))).toBeNull();
    expect(groupNews(before, group([asha], { state: 'ordered' }))).toBeNull();
  });
});
