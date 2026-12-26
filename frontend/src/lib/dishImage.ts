import { APP_PATH } from './config';

/** "Crab Masala (Coastal) (Combo)" -> "Crab Masala" */
export const baseDishName = (name: string) => name.replace(/\s*\([^)]*\)/g, '').trim();

/** "Crab Masala (Coastal) (Combo)" -> "Coastal, Combo"; a plain name is the "Classic" one. */
export const variantLabel = (name: string) =>
  Array.from(name.matchAll(/\(([^)]*)\)/g), (match) => match[1]).join(', ') || 'Classic';

export const dishSlug = (name: string) =>
  baseDishName(name)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');

/** Photo for a dish, 960 wide, or 640 for most screens. <DishImage> shows a drawn plate when the file is missing. */
export const dishImage = (name: string) => `${APP_PATH}food/${dishSlug(name)}.webp`;
export const smallDishImage = (name: string) => `${APP_PATH}food/small/${dishSlug(name)}.webp`;
