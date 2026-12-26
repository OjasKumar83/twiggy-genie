import { Mic, MicOff, Send, Square, X } from 'lucide-react';
import { useState } from 'react';
import { Button } from '../../../components/Button';
import { VOICE_LANGS, type VoiceLang } from './speech';
import type { useSpeechInput } from './useSpeechInput';
import styles from './Voice.module.css';

const LANG_KEY = 'twiggy-voice-lang';

export function useVoiceLang() {
  const [lang, setLang] = useState<VoiceLang>(
    () => VOICE_LANGS.find((option) => option.id === localStorage.getItem(LANG_KEY))?.id ?? 'en-IN',
  );
  return [
    lang,
    (next: VoiceLang) => {
      localStorage.setItem(LANG_KEY, next);
      setLang(next);
    },
  ] as const;
}

interface VoiceBarProps {
  input: ReturnType<typeof useSpeechInput>;
  disabled: boolean;
  speaking: boolean;
  onSpeak: () => void;
  onStopSpeaking: () => void;
  lang: VoiceLang;
  onLang: (lang: VoiceLang) => void;
}

const PRIVACY = 'Your browser may use an online service to understand speech.';

/** The panel shown while the microphone is open. */
export function Listening({ input }: { input: ReturnType<typeof useSpeechInput> }) {
  return (
    <div className={styles.listening}>
      <p className={styles.title} role="status">
        <span className={styles.pulse} aria-hidden>
          <Mic size={22} />
        </span>
        Listening. Speak now.
      </p>
      <p className={styles.transcript} data-empty={!input.transcript}>
        {input.transcript || 'Your words will appear here.'}
      </p>
      <div className={styles.row}>
        <Button onClick={input.finish} icon={<Send aria-hidden size={22} />}>
          Done, send it
        </Button>
        <Button variant="secondary" onClick={input.cancel} icon={<X aria-hidden size={22} />}>
          Cancel
        </Button>
      </div>
      <p className={styles.privacy}>{PRIVACY}</p>
    </div>
  );
}

/** Always in reach under the message box, and never taller than one row and a caption. */
export function VoiceBar({ input, disabled, speaking, onSpeak, onStopSpeaking, lang, onLang }: VoiceBarProps) {
  const stop = speaking && (
    <Button variant="secondary" onClick={onStopSpeaking} icon={<Square aria-hidden size={20} />}>
      Stop reading
    </Button>
  );
  if (!input.supported) {
    return (
      <>
        {stop}
        <p className={styles.unsupported}>
          <MicOff aria-hidden size={20} />
          Voice isn’t available in this browser, so please type.
        </p>
      </>
    );
  }
  return (
    <div className={styles.voice}>
      <div className={styles.row}>
        <Button variant="secondary" disabled={disabled} onClick={onSpeak} icon={<Mic aria-hidden size={22} />}>
          Speak
        </Button>
        {stop || (
          <>
            <label className="visually-hidden" htmlFor="voice-lang">
              Voice language
            </label>
            <select id="voice-lang" value={lang} onChange={(event) => onLang(event.target.value as VoiceLang)}>
              {VOICE_LANGS.map((option) => (
                <option key={option.id} value={option.id}>
                  {option.label}
                </option>
              ))}
            </select>
          </>
        )}
      </div>
      <p className={styles.privacy}>Voice may use an online service.</p>
    </div>
  );
}
