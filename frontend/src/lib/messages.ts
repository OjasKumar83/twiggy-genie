/**
 * The server writes some messages for an AI model ("Ask the user…"). These turn them into plain words
 * for a person, and add what to do next.
 */

import { ApiError } from '../api/http';

const FOR_MODELS = /^(offer|ask the user|say so|tell the user|only if|call |then |retry)/i;

export function plainWords(text: string): string {
  return text
    .split(/(?<=[.!?])\s+/)
    .filter((sentence) => !FOR_MODELS.test(sentence))
    .join(' ')
    .replace(/which is in the user's allergy profile/g, 'which you are allergic to')
    .replace(/the user's/g, 'your')
    .replace(/The user's/g, 'Your')
    .replace(/fit your (\w+) diet/g, (_, diet: string) => `fit your ${DIET_WORDS[diet] ?? diet} diet`)
    .replace(/\btree_nut\b/g, 'tree nuts');
}

const DIET_WORDS: Record<string, string> = { veg: 'vegetarian', nonveg: 'non-veg', jain: 'Jain' };

const FIXED: Record<string, string> = {
  NETWORK: 'We can’t reach Twiggy. Check your internet, then try again.',
  SERVER: 'Something went wrong on our side. Wait a moment, then try again.',
  VALIDATION: 'Some details were not accepted. Check what you typed, then try again.',
  UNAUTHENTICATED: 'You have been signed out. Sign in again to carry on.',
  INVALID_LOGIN: 'That email or password isn’t right. Check both, then try again.',
  EMAIL_TAKEN: 'That email already has an account. Sign in instead, or use another email.',
  CART_CHANGED: 'Your cart, a price or your address changed. Check your order again.',
  CONFIRMATION_EXPIRED: 'That bill is more than 10 minutes old. Check your order again.',
  CONFIRMATION_USED: 'That bill was already used. Look in Orders before ordering again.',
  CONFIRMATION_INVALID: 'That bill is out of date. Check your order again.',
  CANNOT_CANCEL: 'The kitchen has already started, so this order can’t be cancelled.',
  CART_EMPTY: 'Your cart is empty. Add a dish first.',
  INVALID_QUANTITY: 'You can order 1 to 50 of one dish.',
};

const NEXT_STEP: Record<string, string> = {
  ALLERGEN_CONFLICT: 'Please pick another dish.',
  DIET_CONFLICT: 'Please pick another dish.',
  RESTAURANT_CLOSED: 'Please pick another restaurant.',
  OUT_OF_DELIVERY_AREA: 'Change your city in your profile, or pick a restaurant near you.',
};

export function friendlyError(error: unknown): string {
  if (!(error instanceof ApiError)) return 'Something went wrong. Please try again.';
  const fixed = FIXED[error.code];
  if (fixed) return fixed;
  const next = NEXT_STEP[error.code];
  const message = plainWords(error.message);
  return next ? `${message} ${next}` : message;
}

/** Reasons inside a "second_confirmation_required" message. */
export const secondAskReasons = (message: string) =>
  plainWords(message.replace(/^NOT PLACED\.\s*/, ''));

/** Search and menu notes, rewritten for people. */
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
    notes.push('There is no exact match. These are the closest dishes.');
  }
  return notes;
}
