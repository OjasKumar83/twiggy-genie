import { Check, Link2, MessageCircle, Share2 } from 'lucide-react';
import { useState } from 'react';
import type { Group } from '../../api/types';
import { Button, LinkButton } from '../../components/Button';
import { useToast } from '../../components/Toast';
import { useMediaQuery } from '../../lib/useMediaQuery';
import styles from './Group.module.css';

/** Sends the link to friends: the phone's own share menu, or a copy on a computer. */
export function Invite({ group }: { group: Group }) {
  const toast = useToast();
  const [copied, setCopied] = useState(false);
  const touch = useMediaQuery('(pointer: coarse)');
  const shares = touch && 'share' in navigator;
  const text = `I’m ordering from ${group.restaurant_name} on Twiggy. Add your own dishes here:`;

  async function copy() {
    try {
      await navigator.clipboard.writeText(group.link);
      setCopied(true);
      toast('Link copied. Send it to your friends.');
    } catch {
      toast('Your browser would not copy it. Select the link and copy it yourself.', 'error');
    }
  }

  async function share() {
    try {
      await navigator.share({ title: 'Twiggy group order', text, url: group.link });
    } catch (error) {
      // Closing the share menu is not a problem.
      if (!(error instanceof DOMException && error.name === 'AbortError')) await copy();
    }
  }

  return (
    <div className={styles.invite}>
      <div className={styles.inviteButtons}>
        {shares ? (
          <Button variant="stage" large onClick={() => void share()} icon={<Share2 aria-hidden size={20} />}>
            Share link
          </Button>
        ) : (
          <Button
            variant="stage"
            large
            onClick={() => void copy()}
            icon={copied ? <Check aria-hidden size={20} /> : <Link2 aria-hidden size={20} />}
          >
            Copy link
          </Button>
        )}
        <LinkButton
          variant="quiet"
          large
          className={styles.whatsapp}
          to={`https://wa.me/?text=${encodeURIComponent(`${text} ${group.link}`)}`}
          target="_blank"
          rel="noreferrer"
          icon={<MessageCircle aria-hidden size={20} />}
        >
          WhatsApp
        </LinkButton>
      </div>
      {!shares && <p className={styles.link}>{group.link}</p>}
    </div>
  );
}
