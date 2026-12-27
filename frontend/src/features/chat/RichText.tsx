/**
 * The little formatting chat models use: paragraphs, lists and **bold**. Always rendered as text. The only
 * address that becomes a link is a group order on this website.
 */

import { Link } from 'react-router';
import { groupPathIn } from '../../lib/paths';

const links = (text: string) =>
  text.split(/(https?:\/\/[^\s*]+)/g).map((part, i) => {
    const path = i % 2 ? groupPathIn(part) : null;
    return path ? (
      <Link key={i} to={path}>
        {part}
      </Link>
    ) : (
      part
    );
  });

const bold = (line: string) =>
  line.split(/\*\*(.+?)\*\*/g).map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : links(part)));

const BULLET = /^\s*(?:[-*•]|\d+[.)])\s+/;

export function RichText({ text }: { text: string }) {
  const blocks: { list: boolean; lines: string[] }[] = [];
  for (const raw of text.split('\n')) {
    const line = raw.replace(/^#+\s*/, '');
    if (!line.trim()) {
      blocks.push({ list: false, lines: [] });
      continue;
    }
    const list = BULLET.test(line);
    const current = blocks.at(-1);
    if (current && current.lines.length && current.list === list) current.lines.push(line);
    else blocks.push({ list, lines: [line] });
  }

  return (
    <>
      {blocks
        .filter((block) => block.lines.length)
        .map((block, i) =>
          block.list ? (
            <ul key={i}>
              {block.lines.map((line, j) => (
                <li key={j}>{bold(line.replace(BULLET, ''))}</li>
              ))}
            </ul>
          ) : (
            <p key={i}>{bold(block.lines.join(' '))}</p>
          ),
        )}
    </>
  );
}
