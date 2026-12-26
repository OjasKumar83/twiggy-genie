import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { cssName } from '../seasons/cssName';
import { holiday } from '../seasons/holiday';

const src = fileURLToPath(new URL('..', import.meta.url));
const read = (file: string) => readFileSync(join(src, file), 'utf8');
const files = readdirSync(src, { recursive: true, encoding: 'utf8' }).filter((file) => /\.(css|tsx)$/.test(file));

describe('CSS variables', () => {
  it('every var(--name) in the app is defined by the tokens or by the season', () => {
    const fixed = read('styles/tokens.css').matchAll(/^\s*(--[\w-]+):/gm);
    const defined = new Set([...Object.keys(holiday.colors).map(cssName), ...Array.from(fixed, (m) => m[1]!)]);
    const missing = files.flatMap((file) =>
      Array.from(read(file).matchAll(/var\((--[\w-]+)/g), (m) => m[1]!)
        .filter((name) => !defined.has(name))
        .map((name) => `${name} in ${file}`),
    );
    expect(files.length).toBeGreaterThan(20);
    expect(defined.has('--deco1')).toBe(true);
    expect(missing).toEqual([]);
  });
});
