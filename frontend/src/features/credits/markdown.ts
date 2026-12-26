/** Just enough Markdown for a credits file: headings, paragraphs, lists, tables and links. */

export type Block =
  | { kind: 'heading'; text: string }
  | { kind: 'paragraph'; text: string }
  | { kind: 'list'; items: string[] }
  | { kind: 'table'; head: string[]; rows: string[][] };

const cells = (line: string) =>
  line
    .trim()
    .replace(/^\||\|$/g, '')
    .split('|')
    .map((cell) => cell.trim());

export function parseMarkdown(source: string): Block[] {
  const blocks: Block[] = [];
  for (const chunk of source.replace(/<!--[\s\S]*?-->/g, '').split(/\r?\n\s*\r?\n/)) {
    let open: Block | null = null;
    for (const line of chunk.split(/\r?\n/).map((l) => l.trim()).filter(Boolean)) {
      const item = /^(?:[-*+]|\d+\.)\s+(.*)/.exec(line);
      if (line.startsWith('#')) {
        blocks.push({ kind: 'heading', text: line.replace(/^#+\s*/, '') });
        open = null;
      } else if (line.startsWith('|')) {
        if (open?.kind !== 'table') blocks.push((open = { kind: 'table', head: cells(line), rows: [] }));
        else if (!/^[\s|:-]+$/.test(line)) open.rows.push(cells(line));
      } else if (item) {
        if (open?.kind !== 'list') blocks.push((open = { kind: 'list', items: [] }));
        open.items.push(item[1]!);
      } else if (open?.kind === 'list') {
        open.items[open.items.length - 1] += ` ${line}`;
      } else if (open?.kind === 'paragraph') {
        open.text += ` ${line}`;
      } else {
        blocks.push((open = { kind: 'paragraph', text: line }));
      }
    }
  }
  return blocks;
}

export type Span = { text: string; href?: string };

/** Splits out links, written either way, and drops bold and code marks. Only web addresses become links. */
export function spans(text: string): Span[] {
  const plain = (part: string) => part.replace(/\*\*|__|`/g, '');
  const out: Span[] = [];
  let at = 0;
  for (const match of text.matchAll(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|<?(https?:\/\/[^\s<>)|]+[^\s<>)|.,;])>?/g)) {
    if (match.index > at) out.push({ text: plain(text.slice(at, match.index)) });
    const href = match[2] ?? match[3]!;
    out.push({ text: match[1] ? plain(match[1]) : new URL(href).hostname.replace(/^www\./, ''), href });
    at = match.index + match[0].length;
  }
  if (at < text.length) out.push({ text: plain(text.slice(at)) });
  return out;
}
