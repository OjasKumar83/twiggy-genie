import { describe, expect, it } from 'vitest';
import type { SavedDish } from '../../api/types';
import { withSaved } from './savedList';

const dish = (id: string) => ({ dish_id: id }) as SavedDish;
const ids = (list: SavedDish[]) => list.map((item) => item.dish_id);

describe('withSaved', () => {
  it('adds newest first, removes, and can be repeated safely', () => {
    const list = [dish('D1')];
    expect(ids(withSaved(list, dish('D2'), true))).toEqual(['D2', 'D1']);
    expect(ids(withSaved(withSaved(list, dish('D2'), true), dish('D2'), true))).toEqual(['D2', 'D1']);
    expect(ids(withSaved(list, dish('D1'), false))).toEqual([]);
    expect(ids(withSaved(list, dish('D9'), false))).toEqual(['D1']);
  });
});
