import { RotateCcw, Send } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { Button } from '../../components/Button';
import { Dialog } from '../../components/Dialog';
import { GenieMark } from '../../components/GenieMark';
import { ErrorState, Loading } from '../../components/States';
import { useToast } from '../../components/Toast';
import { firstName } from '../../lib/format';
import { friendlyError } from '../../lib/messages';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useMediaQuery } from '../../lib/useMediaQuery';
import { useSeason } from '../../seasons/SeasonProvider';
import { useUser } from '../auth/useSession';
import { CartBar } from '../cart/CartBar';
import { CartPanel } from '../cart/CartPanel';
import styles from './Chat.module.css';
import { ChatItemView } from './ChatItemView';
import { useChat } from './ChatProvider';
import { openPreviewKey } from './chatReducer';

export function ChatPage() {
  useDocumentTitle('Genie');
  const { items, busy, history, historyError, load, send, reset } = useChat();
  const user = useUser();
  const { season } = useSeason();
  const toast = useToast();
  const location = useLocation();
  const navigate = useNavigate();
  const wide = useMediaQuery('(min-width: 62rem)');
  const [text, setText] = useState('');
  const [confirmReset, setConfirmReset] = useState(false);
  const log = useRef<HTMLDivElement>(null);
  const stick = useRef(true);
  const lastTop = useRef(0);
  const handled = useRef('');

  useEffect(load, [load]);

  // A wish typed on the home screen is sent once, after earlier messages have loaded.
  const wish = (location.state as { message?: string } | null)?.message;
  useEffect(() => {
    if (!wish || history !== 'ready' || busy || handled.current === location.key) return;
    handled.current = location.key;
    stick.current = true;
    send(wish);
    void navigate('/genie', { replace: true });
  }, [wish, history, busy, location.key, send, navigate]);

  // Follow new messages unless the reader has scrolled up.
  useEffect(() => {
    const box = log.current;
    if (box && stick.current) box.scrollTop = box.scrollHeight;
  }, [items, busy]);

  const say = (message: string) => {
    if (!message.trim() || busy) return;
    stick.current = true;
    send(message.trim());
  };

  const open = busy ? null : openPreviewKey(items);
  const last = items.at(-1);
  const spoken = !busy && last?.kind === 'assistant' ? last.text.replace(/\*\*/g, '') : '';
  const thinking = busy && (!last || last.kind === 'user' || (last.kind === 'tools' && last.steps.every((s) => s.ok !== undefined)));

  return (
    <div className={styles.page}>
      <section className={styles.chat} aria-labelledby="chat-title">
        <header className={styles.head}>
          <GenieMark size={44} />
          <div>
            <h1 id="chat-title">Genie</h1>
            <p>Your ordering helper</p>
          </div>
          {items.length > 0 && (
            <Button variant="secondary" onClick={() => setConfirmReset(true)} icon={<RotateCcw aria-hidden size={20} />}>
              Start over
            </Button>
          )}
        </header>

        <div
          ref={log}
          className={styles.log}
          onScroll={(event) => {
            // Only scrolling up stops the following. A tall new bill also leaves a gap below, briefly.
            const box = event.currentTarget;
            if (box.scrollHeight - box.scrollTop - box.clientHeight < 120) stick.current = true;
            else if (box.scrollTop < lastTop.current) stick.current = false;
            lastTop.current = box.scrollTop;
          }}
          tabIndex={0}
          aria-label="Conversation"
          role="region"
        >
          {history === 'loading' || history === 'idle' ? (
            <Loading label="Opening your chat…" />
          ) : history === 'failed' ? (
            <>
              <ErrorState error={historyError} onRetry={load} />
              <p className={styles.hint}>
                You can still <Link to="/">order from the menus</Link>.
              </p>
            </>
          ) : !items.length && !wish ? (
            <div className={styles.welcome}>
              <GenieMark size={72} />
              <h2>Hi {firstName(user.name)}, what sounds good?</h2>
              <p>Say it your way. I find dishes, fill your cart and wait for your yes before ordering.</p>
              <div className={styles.ideas}>
                {[...season.dishes.slice(0, 2), 'Something veg under ₹300'].map((idea) => (
                  <Button key={idea} variant="secondary" wide onClick={() => say(idea)}>
                    {idea}
                  </Button>
                ))}
              </div>
            </div>
          ) : (
            items.map((item) => (
              <ChatItemView key={item.key} item={item} answerable={item.key === open} onSay={say} />
            ))
          )}
          {thinking && (
            <p className={styles.thinking}>
              <span aria-hidden>
                <i />
                <i />
                <i />
              </span>
              Genie is thinking
            </p>
          )}
        </div>
        <p className="visually-hidden" role="status">
          {spoken}
        </p>

        <div className={styles.dock}>
          {!wide && <CartBar />}
          <form
            className={styles.composer}
            onSubmit={(event) => {
              event.preventDefault();
              if (busy) return;
              say(text);
              setText('');
            }}
          >
            <label htmlFor="message" className="visually-hidden">
              Message to Genie
            </label>
            <input
              id="message"
              value={text}
              maxLength={1000}
              autoComplete="off"
              placeholder="Type what you want"
              disabled={history !== 'ready'}
              onChange={(event) => setText(event.target.value)}
            />
            <Button type="submit" busy={busy} disabled={history !== 'ready' || !text.trim()} icon={<Send aria-hidden size={22} />}>
              Send
            </Button>
          </form>
        </div>
      </section>

      {wide && (
        <aside className={styles.side} aria-labelledby="chat-cart">
          <h2 id="chat-cart">Your cart</h2>
          <CartPanel />
        </aside>
      )}

      <Dialog open={confirmReset} onClose={() => setConfirmReset(false)} title="Start over?">
        <div className={styles.confirm}>
          <p>This clears the conversation with Genie.</p>
          <Button
            wide
            onClick={() => {
              setConfirmReset(false);
              reset().catch((error: unknown) => toast(friendlyError(error), 'error'));
            }}
          >
            Yes, clear the chat
          </Button>
          <Button wide variant="secondary" onClick={() => setConfirmReset(false)}>
            Keep the chat
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
