import { describe, expect, it } from 'vitest';
import { ApiError } from '../api/http';
import { friendlyError, friendlyNotes } from './messages';

describe('error messages', () => {
  it('uses the server’s words and adds what to do', () => {
    expect(friendlyError(new ApiError('ALLERGEN_CONFLICT', 'Not added: it contains something you avoid', 409))).toBe(
      'Not added: it contains something you avoid. Please pick another dish.',
    );
  });

  it('keeps technical wording away from people', () => {
    expect(friendlyError(new ApiError('CONFIRMATION_INVALID', 'Unknown confirmation id. Call preview_order first.', 400))).toBe(
      'That bill is out of date. Check your order again.',
    );
  });

  it('says in its own words when results are only the closest ones', () => {
    expect(
      friendlyNotes(
        "Nothing available matches 'biryani' exactly. These are the closest dishes. Tell the user they are different before adding one.",
      ),
    ).toEqual(['We couldn’t find “biryani” exactly. These are the closest dishes, so check the name before you add one.']);
    expect(friendlyNotes(null)).toEqual([]);
  });
});
