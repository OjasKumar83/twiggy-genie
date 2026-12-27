import { ArrowUp, RotateCcw } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { Button } from '../../components/Button';
import { Dialog } from '../../components/Dialog';
import { GenieMark } from '../../components/GenieMark';
import { ErrorState, Loading, Notice } from '../../components/States';
import { useToast } from '../../components/Toast';
import { firstName } from '../../lib/format';
import { friendlyError } from '../../lib/messages';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useMediaQuery } from '../../lib/useMediaQuery';
import { useUser } from '../auth/useSession';
import { CartBar } from '../cart/CartBar';
import { CartPanel } from '../cart/CartPanel';
import { room } from '../room/engine';
import styles from './Chat.module.css';
import { ChatItemView } from './ChatItemView';
import { useChat } from './ChatProvider';
import { GenieRemembers } from './GenieRemembers';
import { openPreviewKey } from './chatReducer';
import { spokenReply } from './voice/speech';
import { useReadAloud } from './voice/useReadAloud';
import { useSpeechInput } from './voice/useSpeechInput';
import { Listening, SpeakButton, useVoiceLang, VoiceNote } from './voice/VoiceBar';

export function ChatPage() {
  useDocumentTitle('Genie');
  const { items, busy, suggestions, memory, history, historyError, load, send, reset } = useChat();
  const user = useUser();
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

  const { speaking, hasHindi, speak, stop: stopSpeaking } = useReadAloud();
  const [lang, setLang] = useVoiceLang();
  /** Set by a spoken message: the reply to read out is whatever arrives after this item. */
  const readAfter = useRef<number | null>(null);
  const voice = useSpeechInput((heard) => {
    if (busy) return;
    readAfter.current = items.at(-1)?.key ?? 0;
    stick.current = true;
    send(heard);
  });

  const { start: listen } = voice;

  useEffect(load, [load]);

  useEffect(() => {
    if (busy || readAfter.current === null) return;
    const reply = spokenReply(items, readAfter.current);
    const over = items.some((item) => item.key > readAfter.current! && (item.kind === 'order' || item.kind === 'error'));
    readAfter.current = null;
    // A conversation: Genie answers aloud, then listens again, until an order is placed or nobody speaks.
    speak(reply, () => {
      if (!over && !document.hidden) listen(lang, true);
    });
  }, [busy, items, speak, listen, lang]);

  // A wish typed on the home screen is sent once, after earlier messages have loaded.
  const wish = (location.state as { message?: string } | null)?.message;
  useEffect(() => {
    if (!wish || history !== 'ready' || busy || handled.current === location.key) return;
    handled.current = location.key;
    stick.current = true;
    send(wish);
    void navigate(PATHS.genie, { replace: true });
  }, [wish, history, busy, location.key, send, navigate]);

  // Follow new messages unless the reader has scrolled up.
  useEffect(() => {
    const box = log.current;
    if (box && stick.current && items.length) box.scrollTop = box.scrollHeight;
  }, [items, busy]);

  // A voice problem is shown at the end of the conversation, so bring it into view.
  useEffect(() => {
    const box = log.current;
    if (box && voice.problem) box.scrollTop = box.scrollHeight;
  }, [voice.problem, voice.phase]);

  /** Typed or tapped, so the reply stays on screen only. */
  const say = (message: string, dishId?: string) => {
    if (!message.trim() || busy) return;
    stopSpeaking();
    voice.cancel();
    voice.clearProblem();
    readAfter.current = null;
    stick.current = true;
    send(message.trim(), dishId);
  };

  const answer = () => {
    stopSpeaking(); // so the microphone does not hear Genie
    listen(lang);
  };

  // The background stirs faster while Genie works.
  useEffect(() => {
    room.cook(busy);
    return () => room.cook(false);
  }, [busy]);

  const open = busy ? null : openPreviewKey(items);
  const last = items.at(-1);
  // An open bill already has a big "Yes, order" button.
  const chips = busy || !items.length ? [] : suggestions.slice(open === null ? 0 : 1);
  const spoken = !busy && last?.kind === 'assistant' ? last.text.replace(/\*\*/g, '') : '';
  const thinking = busy && (!last || last.kind === 'user' || (last.kind === 'tools' && last.steps.every((s) => s.ok !== undefined)));

  return (
    <div className={styles.page}>
      <section className={styles.chat} aria-labelledby="chat-title">
        <header className={styles.head}>
          <GenieMark size={44} busy={busy} />
          <div>
            <h1 id="chat-title">Genie</h1>
            <p>{busy ? 'On it…' : 'Orders only after your yes'}</p>
          </div>
          {items.length > 0 && (
            <Button variant="quiet" onClick={() => setConfirmReset(true)} icon={<RotateCcw aria-hidden size={18} />}>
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
                You can still <Link to={PATHS.home}>order from the menus</Link>.
              </p>
            </>
          ) : !items.length && !wish ? (
            <div className={styles.welcome}>
              <h2>Hi {firstName(user.name)}, what sounds good?</h2>
              <p>Say it your way. I find dishes, fill your cart and wait for your yes before ordering.</p>
              <div className={styles.ideas}>
                {suggestions.map((idea) => (
                  <button key={idea} type="button" onClick={() => say(idea)}>
                    {idea}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            items.map((item) => (
              <ChatItemView
                key={item.key}
                item={item}
                answerable={item.key === open}
                busy={busy}
                onSay={say}
              />
            ))
          )}
          {thinking && (
            <p className={styles.thinking}>
              <GenieMark size={36} busy />
              <span>Genie is thinking</span>
            </p>
          )}
          {voice.problem && (
            <Notice tone="warn">
              <p role="alert">{voice.problem}</p>
            </Notice>
          )}
        </div>
        <p className="visually-hidden" role="status">
          {spoken}
        </p>

        <div className={styles.dock}>
          <GenieRemembers memory={memory} />
          {chips.length > 0 && (
            <div className={styles.chips} role="group" aria-label="Quick replies">
              {chips.map((chip) => (
                <button key={chip} type="button" onClick={() => say(chip)}>
                  {chip}
                </button>
              ))}
            </div>
          )}
          {!wide && voice.phase === 'off' && <CartBar />}
          {voice.phase !== 'off' ? (
            <Listening input={voice} />
          ) : (
            <>
              <form
                className={styles.composer}
                onSubmit={(event) => {
                  event.preventDefault();
                  if (busy) return;
                  say(text);
                  setText('');
                }}
              >
                <SpeakButton
                  input={voice}
                  disabled={busy || history !== 'ready'}
                  onSpeak={answer}
                />
                <label htmlFor="message" className="visually-hidden">
                  Message to Genie
                </label>
                <input
                  id="message"
                  value={text}
                  maxLength={1000}
                  autoComplete="off"
                  placeholder="Tell Genie what you want"
                  disabled={history !== 'ready'}
                  onChange={(event) => setText(event.target.value)}
                />
                <button type="submit" className={styles.send} disabled={busy || history !== 'ready' || !text.trim()} aria-label="Send">
                  <ArrowUp aria-hidden size={22} strokeWidth={2.5} />
                </button>
              </form>
              <VoiceNote input={voice} speaking={speaking} onStopSpeaking={stopSpeaking} onAnswer={answer} lang={lang} onLang={setLang} hasHindi={hasHindi} />
            </>
          )}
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
              stopSpeaking();
              voice.cancel();
              readAfter.current = null;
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
