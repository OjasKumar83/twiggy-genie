import { describe, expect, it } from 'vitest';
import { parseMarkdown, spans } from './markdown';

describe('credits markdown', () => {
  it('reads headings, lists and tables', () => {
    const blocks = parseMarkdown(
      '# Credits\n\nPhotos used\nin the app.\n\n- one\n- two\n\n| Dish | Author |\n|---|---|\n| Dosa | A |\n',
    );
    expect(blocks).toEqual([
      { kind: 'heading', text: 'Credits' },
      { kind: 'paragraph', text: 'Photos used in the app.' },
      { kind: 'list', items: ['one', 'two'] },
      { kind: 'table', head: ['Dish', 'Author'], rows: [['Dosa', 'A']] },
    ]);
  });

  it('makes links only from web addresses', () => {
    expect(spans('By **A** ([source](https://commons.wikimedia.org/x))')).toEqual([
      { text: 'By A (' },
      { text: 'source', href: 'https://commons.wikimedia.org/x' },
      { text: ')' },
    ]);
    expect(spans('See <https://www.example.org/a>.')[1]).toEqual({
      text: 'example.org',
      href: 'https://www.example.org/a',
    });
    expect(spans('[bad](javascript:alert(1))').some((span) => span.href)).toBe(false);
  });
});
