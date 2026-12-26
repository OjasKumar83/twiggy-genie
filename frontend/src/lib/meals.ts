/** What people in India tend to eat at this hour. Only names the menus actually use. */

interface Meal {
  id: 'breakfast' | 'lunch' | 'snacks' | 'dinner' | 'late';
  greeting: string;
  title: string;
  /** India time, from this hour up to the next meal's. */
  from: number;
  /** Best first. The last few are there for cities that do not sell the usual ones. */
  dishes: string[];
}

export const MEALS: Meal[] = [
  {
    id: 'breakfast',
    greeting: 'Good morning',
    title: 'For breakfast',
    from: 5,
    dishes: [
      'Masala Dosa',
      'Idli Sambar',
      'Medu Vada',
      'Rava Upma',
      'Aloo Paratha',
      'Mysore Masala Dosa',
      'Chole Bhature',
      'Millet Khichdi',
      'Sprouts Chaat',
      'Fruit Custard',
      'Quinoa Salad',
    ],
  },
  {
    id: 'lunch',
    greeting: 'Good afternoon',
    title: 'For lunch',
    from: 11,
    dishes: [
      'Veg Thali',
      'Hyderabadi Chicken Biryani',
      'Dal Makhani',
      'Lemon Rice',
      'Veg Dum Biryani',
      'Egg Biryani',
      'Paneer Butter Masala',
      'Chole Bhature',
      'Jeera Rice',
      'Paneer Biryani',
      'Millet Khichdi',
      'Paneer Tikka Salad',
    ],
  },
  {
    id: 'snacks',
    greeting: 'Good evening',
    title: 'Snack time',
    from: 16,
    dishes: [
      'Vada Pav',
      'Pav Bhaji',
      'Bhel Puri',
      'Pani Puri',
      'Dabeli',
      'Sprouts Chaat',
      'Chicken Kathi Roll',
      'Medu Vada',
      'Idli Sambar',
      'Masala Dosa',
      'Paneer Tikka Salad',
      'Peanut Chikki',
    ],
  },
  {
    id: 'dinner',
    greeting: 'Good evening',
    title: 'For dinner tonight',
    from: 19,
    dishes: [
      'Paneer Butter Masala',
      'Butter Chicken',
      'Hyderabadi Chicken Biryani',
      'Dal Makhani',
      'Rogan Josh',
      'Kadai Paneer',
      'Paneer Biryani',
      'Mutton Biryani',
      'Chettinad Chicken',
      'Veg Thali',
      'Veg Dum Biryani',
      'Millet Khichdi',
      'Paneer Tikka Salad',
      'Aloo Paratha',
    ],
  },
  {
    id: 'late',
    greeting: 'Up late',
    title: 'Late night bites',
    from: 23,
    dishes: [
      'Egg Fried Rice',
      'Schezwan Fried Rice',
      'Veg Hakka Noodles',
      'Chicken Kathi Roll',
      'Egg Biryani',
      'Chilli Paneer',
      'Chocolate Brownie',
      'Gulab Jamun',
      'Millet Khichdi',
      'Grilled Chicken Bowl',
      'Paneer Biryani',
      'Veg Dum Biryani',
      'Paneer Tikka Salad',
    ],
  },
];

const indiaHour = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', hour: '2-digit', hourCycle: 'h23' });

export function mealAt(now: Date = new Date()): Meal {
  const hour = Number(indiaHour.format(now));
  // Before the first meal of the day it is still late night.
  return MEALS.findLast((meal) => hour >= meal.from) ?? MEALS.at(-1)!;
}
