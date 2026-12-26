import { ArrowLeft } from 'lucide-react';
import { Link } from 'react-router';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import styles from './Credits.module.css';
import { parseMarkdown, spans } from './markdown';

// Read at build time. A glob builds even while the file has not been added yet.
const files = import.meta.glob<string>('../../../../docs/ASSETS.md', {
  query: '?raw',
  import: 'default',
  eager: true,
});
const blocks = parseMarkdown(Object.values(files)[0] ?? '');

const Text = ({ children }: { children: string }) =>
  spans(children).map((span, i) =>
    span.href ? (
      <a key={i} href={span.href} target="_blank" rel="noreferrer">
        {span.text}
      </a>
    ) : (
      span.text
    ),
  );

export function CreditsPage() {
  useDocumentTitle('Photo credits');
  return (
    <div className={styles.page}>
      <Link to={PATHS.home} className={styles.back}>
        <ArrowLeft aria-hidden size={22} />
        Back home
      </Link>
      <h1>Photo credits</h1>
      {!blocks.length && <p>No credits have been added yet.</p>}
      {blocks.map((block, i) => {
        // The page already has its title.
        if (block.kind === 'heading') return i === 0 ? null : <h2 key={i}>{block.text}</h2>;
        if (block.kind === 'paragraph') {
          return (
            <p key={i}>
              <Text>{block.text}</Text>
            </p>
          );
        }
        if (block.kind === 'list') {
          return (
            <ul key={i} className={styles.list}>
              {block.items.map((item, n) => (
                <li key={n}>
                  <Text>{item}</Text>
                </li>
              ))}
            </ul>
          );
        }
        // A table becomes one card per row, which also fits a phone.
        return (
          <ul key={i} className={styles.rows}>
            {block.rows.map((row, n) => (
              <li key={n}>
                <dl>
                  {row.map((cell, c) => (
                    <div key={c}>
                      <dt>{block.head[c]}</dt>
                      <dd>
                        <Text>{cell}</Text>
                      </dd>
                    </div>
                  ))}
                </dl>
              </li>
            ))}
          </ul>
        );
      })}
    </div>
  );
}
