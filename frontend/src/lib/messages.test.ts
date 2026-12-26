import { describe, expect, it } from 'vitest';
import { ApiError } from '../api/http';
import { friendlyError, friendlyNotes, secondAskReasons } from './messages';

describe('messages written for a model are rewritten for people', () => {
  it('keeps the reason and drops the instruction', () => {
    const error = new ApiError(
      'ALLERGEN_CONFLICT',
      "Gulab Jamun contains dairy, which is in the user's allergy profile. It cannot be ordered. Offer a safe alternative.",
      409,
    );
    expect(friendlyError(error)).toBe(
      'Gulab Jamun contains dairy, which you are allergic to. It cannot be ordered. Please pick another dish.',
    );
  });

  it('turns a second ask into its reason only', () => {
    expect(
      secondAskReasons(
        "NOT PLACED. The total of ₹2400 is above ₹2000. The total of ₹2400 is above the user's usual budget of ₹500. Ask the user to confirm again. Only if they say yes, call place_order with this new confirmation_id.",
      ),
    ).toBe('The total of ₹2400 is above ₹2000. The total of ₹2400 is above your usual budget of ₹500.');
  });

  it('summarises search notes', () => {
    expect(
      friendlyNotes(
        "Nothing available matches 'x' exactly. These are the closest dishes. Tell the user they are different before adding one.",
      ),
    ).toEqual(['There is no exact match. These are the closest dishes.']);
    expect(friendlyNotes(null)).toEqual([]);
  });
});
