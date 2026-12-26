import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

const src = fileURLToPath(new URL('..', import.meta.url));
const read = (file: string) => readFileSync(join(src, file), 'utf8');
const files = readdirSync(src, { recursive: true, encoding: 'utf8' }).filter((file) => /\.(css|tsx)$/.test(file));

describe('CSS variables', () => {
  it('every var(--name) in the app is defined', () => {
    const fixed = read('styles/tokens.css').matchAll(/^\s*(--[\w-]+):/gm);
    const defined = new Set(Array.from(fixed, (m) => m[1]!));
    // A few are set next to where they are used, such as a plate's angle.
    for (const file of files) {
      for (const m of read(file).matchAll(/(--[\w-]+)'?:|setProperty\('(--[\w-]+)'/g)) defined.add((m[1] ?? m[2])!);
    }
    const missing = files.flatMap((file) =>
      Array.from(read(file).matchAll(/var\((--[\w-]+)/g), (m) => m[1]!)
        .filter((name) => !defined.has(name))
        .map((name) => `${name} in ${file}`),
    );
    expect(files.length).toBeGreaterThan(20);
    expect(defined.has('--accent')).toBe(true);
    expect(missing).toEqual([]);
  });
});
