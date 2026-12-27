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

const PRIVACY = 'An online service turns your voice into text. Twiggy doesn’t keep the recording.';

/** The panel shown while the microphone is open. */
export function Listening({ input }: { input: ReturnType<typeof useSpeechInput> }) {
  const listening = input.phase === 'listening';
  return (
    <div className={styles.listening}>
      <p className={styles.title} role="status">
        <span className={styles.wave} data-still={!listening} aria-hidden>
          <i />
          <i />
          <i />
          <i />
          <i />
        </span>
        {listening ? 'Listening. Speak now.' : 'Got it. One moment…'}
      </p>
      <p className={styles.transcript} data-empty={!input.transcript}>
        {input.transcript || (listening ? 'I’ll send it when you stop talking.' : 'Turning your voice into words.')}
      </p>
      <div className={styles.row}>
        <Button onClick={input.finish} disabled={!listening} icon={<Send aria-hidden size={22} />}>
          Send now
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
  onAnswer: () => void;
  lang: VoiceLang;
  onLang: (lang: VoiceLang) => void;
  hasHindi: boolean;
}

/** One line under the message box: which language Genie listens for, or how to stop it reading. */
export function VoiceNote({ input, speaking, onStopSpeaking, onAnswer, lang, onLang, hasHindi }: NoteProps) {
  if (speaking) {
    return (
      <div className={styles.note}>
        <Button variant="secondary" onClick={onStopSpeaking} icon={<Square aria-hidden size={16} fill="currentColor" />}>
          Stop
        </Button>
        <Button variant="secondary" onClick={onAnswer} icon={<Mic aria-hidden size={18} />}>
          Answer now
        </Button>
      </div>
    );
  }
  if (!input.supported) {
    return (
      <p className={styles.note}>
        <MicOff aria-hidden size={16} />
        This browser can’t hear you. Please type, or open Twiggy in Google Chrome.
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
      <span>
        {lang === 'hi-IN' && !hasHindi
          ? 'This browser has no Hindi voice, so Hindi replies stay on screen.'
          : 'Genie answers aloud, then listens again.'}
      </span>
    </div>
  );
}
