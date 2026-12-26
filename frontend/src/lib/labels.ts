import type { Diet, VegType } from '../api/types';

export const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune'] as const;

export const DIETS: { value: Diet; label: string; hint: string }[] = [
  { value: 'veg', label: 'Vegetarian', hint: 'No meat, fish or egg' },
  { value: 'jain', label: 'Jain', hint: 'Vegetarian, made the Jain way' },
  { value: 'eggetarian', label: 'Vegetarian + egg', hint: 'Egg is fine, no meat or fish' },
  { value: 'nonveg', label: 'I eat everything', hint: 'Veg, egg, meat and seafood' },
];

export const ALLERGENS: { value: string; label: string }[] = [
  { value: 'dairy', label: 'Milk and dairy' },
  { value: 'gluten', label: 'Gluten (wheat)' },
  { value: 'peanut', label: 'Peanuts' },
  { value: 'tree_nut', label: 'Tree nuts' },
  { value: 'soy', label: 'Soy' },
  { value: 'egg', label: 'Egg' },
  { value: 'shellfish', label: 'Shellfish' },
];

export const allergenLabel = (value: string) =>
  ALLERGENS.find((item) => item.value === value)?.label ?? value.replace(/_/g, ' ');

export const VEG_LABELS: Record<VegType, string> = {
  veg: 'Veg',
  egg: 'Has egg',
  nonveg: 'Non-veg',
};

export const SPICE_LABELS = ['Not spicy', 'Very mild', 'Mild', 'Medium spicy', 'Spicy', 'Very spicy'];

export const PRICE_BANDS = ['', 'Easy on the pocket', 'Mid-priced', 'A bit pricier', 'Premium'];
