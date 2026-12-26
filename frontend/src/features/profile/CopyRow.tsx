import { Check, Copy } from 'lucide-react';
import { useRef, useState } from 'react';
import { Button } from '../../components/Button';
import { useToast } from '../../components/Toast';
import styles from './Profile.module.css';

/** `shown` lets a secret be abbreviated on screen while Copy takes the whole value. */
export function CopyRow({ label, value, shown = value }: { label: string; value: string; shown?: string }) {
  const [copied, setCopied] = useState(false);
  const text = useRef<HTMLElement>(null);
  const toast = useToast();

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      toast(`${label} copied`);
    } catch {
      // No clipboard access: show the full value, selected, to copy by hand.
      if (text.current) {
        text.current.textContent = value;
        window.getSelection()?.selectAllChildren(text.current);
      }
      toast('Couldn’t copy. The text is selected, so copy it yourself.', 'error');
    }
  }

  return (
    <div className={styles.copyRow}>
      <p>{label}</p>
      <code ref={text}>{shown}</code>
      <Button variant="secondary" onClick={() => void copy()} icon={copied ? <Check aria-hidden size={20} /> : <Copy aria-hidden size={20} />} aria-label={`Copy ${label.toLowerCase()}`}>
        {copied ? 'Copied' : 'Copy'}
      </Button>
    </div>
  );
}
