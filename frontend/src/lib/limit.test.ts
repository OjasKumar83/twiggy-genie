import { describe, expect, it } from 'vitest';
import { createLimiter } from './limit';

describe('createLimiter', () => {
  it('never runs more than the limit and finishes everything, failures included', async () => {
    const run = createLimiter(4);
    let active = 0;
    let peak = 0;
    const task = (i: number) => async () => {
      peak = Math.max(peak, ++active);
      await new Promise((resolve) => setTimeout(resolve, i % 3));
      active--;
      if (i === 2) throw new Error('boom');
      return i;
    };
    const results = await Promise.allSettled(Array.from({ length: 14 }, (_, i) => run(task(i))));
    expect(peak).toBe(4);
    expect(results.filter((r) => r.status === 'fulfilled')).toHaveLength(13);
    await expect(run(async () => 'after')).resolves.toBe('after');
  });
});
