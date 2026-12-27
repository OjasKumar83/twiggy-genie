import { describe, expect, it } from 'vitest';
import { freshEars, hearLevel, heardVoice, isFinished } from './ears';

/** Plays [loudness, milliseconds] pairs in steps of 50 ms and stops when the recorder would. */
function play(...sounds: [number, number][]) {
  let ears = freshEars();
  for (const [level, length] of sounds) {
    for (let ms = 0; ms < length && !isFinished(ears); ms += 50) ears = hearLevel(ears, level, 50);
  }
  return ears;
}

describe('when to stop recording', () => {
  it('ends shortly after somebody stops talking, but not at a short pause', () => {
    const ears = play([0.002, 500], [0.1, 1000], [0.002, 800], [0.1, 500], [0.002, 5000]);
    expect(heardVoice(ears)).toBe(true);
    expect(ears.total).toBe(500 + 1000 + 800 + 500 + 1300);
  });

  it('hears a short yes', () => {
    expect(heardVoice(play([0.002, 600], [0.06, 300], [0.002, 3000]))).toBe(true);
  });

  it('gives up when nobody speaks, also with a fan running or after one click', () => {
    for (const ears of [play([0, 9000]), play([0.03, 9000]), play([0.002, 500], [0.3, 50], [0.002, 9000])]) {
      expect(heardVoice(ears)).toBe(false);
      expect(ears.total).toBe(8000);
    }
  });

  it('lets a long sentence run, but never beyond 20 seconds', () => {
    const syllables = Array.from({ length: 200 }, (_, i): [number, number] => (i % 2 ? [0.004, 50] : [0.1, 400]));
    expect(play(...syllables).total).toBe(20_000);
  });
});
