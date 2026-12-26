import { describe, expect, it } from 'vitest';
import { offerState } from './offerState';

const offer = { restaurant_id: 'R001', title: '₹75 off above ₹399', min_subtotal: 399 };

describe('offerState', () => {
  it('never offers to apply below the minimum, and says when an applied offer is waiting', () => {
    expect(offerState({ ...offer, applied: false, saving: 0, add_more: 120 })).toBe('short');
    expect(offerState({ ...offer, applied: false, saving: 75, add_more: 0 })).toBe('ready');
    expect(offerState({ ...offer, applied: true, saving: 75, add_more: 0 })).toBe('saving');
    expect(offerState({ ...offer, applied: true, saving: 0, add_more: 120 })).toBe('waiting');
    expect(offerState({ ...offer, applied: false, saving: 0, add_more: 0 })).toBe('none');
  });
});
