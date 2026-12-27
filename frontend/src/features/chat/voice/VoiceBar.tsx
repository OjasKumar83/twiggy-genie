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

const PRIVACY = 'Your browser may use an online service to understand speech.';

/** The panel shown while the microphone is open. */
export function Listening({ input }: { input: ReturnType<typeof useSpeechInput> }) {
  return (
    <div className={styles.listening}>
      <p className={styles.title} role="status">
        <span className={styles.wave} aria-hidden>
          <i />
          <i />
          <i />
          <i />
          <i />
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

interface SpeakProps {
  input: ReturnType<typeof useSpeechInput>;
  disabled: boolean;
  onSpeak: () => void;
}

/** The microphone, inside the message box. */
export function SpeakButton({ input, disabled, onSpeak }: SpeakProps) {
  if (!input.supported) return null;
  return (
    <button type="button" className={styles.mic} disabled={disabled} onClick={onSpeak} aria-label="Speak to Genie">
      <Mic aria-hidden size={22} />
    </button>
  );
}

interface NoteProps {
  input: ReturnType<typeof useSpeechInput>;
  speaking: boolean;
  onStopSpeaking: () => void;
  lang: VoiceLang;
  onLang: (lang: VoiceLang) => void;
}

/** One line under the message box: which language Genie listens for, or how to stop it reading. */
export function VoiceNote({ input, speaking, onStopSpeaking, lang, onLang }: NoteProps) {
  if (speaking) {
    return (
      <div className={styles.note}>
        <Button variant="secondary" onClick={onStopSpeaking} icon={<Square aria-hidden size={16} fill="currentColor" />}>
          Stop reading
        </Button>
      </div>
    );
  }
  if (!input.supported) {
    return (
      <p className={styles.note}>
        <MicOff aria-hidden size={16} />
        This browser can’t hear you. To talk to Genie, open Twiggy in Google Chrome.
      </p>
    );
  }
  return (
    <div className={styles.note}>
      <label htmlFor="voice-lang">Speak in</label>
      <select id="voice-lang" value={lang} onChange={(event) => onLang(event.target.value as VoiceLang)}>
        {VOICE_LANGS.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
          </option>
        ))}
      </select>
      <span>Voice may use an online service.</span>
    </div>
  );
}
