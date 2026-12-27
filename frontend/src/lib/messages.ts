/**
 * The server's error messages are written for people. These add what to do next, and cover the few codes
 * that still arrive with technical wording.
 */

import { ApiError } from '../api/http';

const OUR_WORDS: Record<string, string> = {
  NETWORK: 'We can’t reach Twiggy. Check your internet, then try again.',
  SLOW: 'Twiggy is very busy right now. Wait a moment, then try again.',
  TOO_MANY_REQUESTS: 'That was a lot at once. Wait a minute, then try again.',
  UNTRUSTED_ORIGIN: 'This website is not allowed to use Twiggy yet. Its address must be added to the backend.',
  SERVER: 'Something went wrong on our side. Wait a moment, then try again.',
  VALIDATION: 'Some details were not accepted. Check what you typed, then try again.',
  UNAUTHENTICATED: 'You have been signed out. Sign in again to carry on.',
  INVALID_LOGIN: 'That email or password isn’t right. Check both, then try again.',
  EMAIL_TAKEN: 'That email already has an account. Sign in instead, or use another email.',
  CONFIRMATION_USED: 'That bill was already used. Look in Orders before ordering again.',
  CONFIRMATION_INVALID: 'That bill is out of date. Check your order again.',
  NOT_IN_CART: 'That dish is no longer in your cart.',
  DISH_NOT_FOUND: 'That dish is no longer on the menu. Please pick another.',
  GROUP_NOT_FOUND: 'We can’t find this group order. Check that you have the whole link.',
  RESTAURANT_NOT_FOUND: 'We can’t find that restaurant. Go back and pick another.',
};

const NEXT_STEP: Record<string, string> = {
  ALLERGEN_CONFLICT: 'Please pick another dish.',
  DIET_CONFLICT: 'Please pick another dish.',
  GROUP_ALREADY_OPEN: 'Order it or close it before you start another.',
  GROUP_NEEDS_RESTAURANT: 'Add a dish, or open a menu.',
  RESTAURANT_CLOSED: 'Please pick another restaurant.',
  OUT_OF_DELIVERY_AREA: 'Change your city in your profile, or pick a restaurant near you.',
  CART_EMPTY: 'Add a dish first.',
  CART_CHANGED: 'Please check it before you order.',
  CONFIRMATION_EXPIRED: 'Please check it before you order.',
};

const sentence = (text: string) => (/[.!?]$/.test(text) ? text : `${text}.`);

export function friendlyError(error: unknown): string {
  if (!(error instanceof ApiError)) return 'Something went wrong. Please try again.';
  const ours = OUR_WORDS[error.code];
  if (ours) return ours;
  const next = NEXT_STEP[error.code];
  return next ? `${sentence(error.message)} ${next}` : sentence(error.message);
}

/** Search and menu notes are still written for an AI model, so we say what they mean in our own words. */
export function friendlyNotes(note: string | null): string[] {
  if (!note) return [];
  const notes: string[] = [];
  const unlabelled = /Menus carry no label for: ([^.]+)\./.exec(note)?.[1];
  if (unlabelled) {
    notes.push(
      `Menus don’t label ${unlabelled.replace(/_/g, ' ')}. We only checked dish names, so please confirm with the restaurant.`,
    );
  }
  if (note.includes('every one conflicts')) {
    notes.push('Some dishes matched, but none fit your diet and allergies.');
  }
  if (note.includes('closest dishes')) {
    const asked = /Nothing available matches '([^']+)' exactly/.exec(note)?.[1];
    notes.push(
      `We couldn’t find ${asked ? `“${asked}”` : 'that'} exactly. These are the closest dishes, so check the name before you add one.`,
    );
  }
  return notes;
}
