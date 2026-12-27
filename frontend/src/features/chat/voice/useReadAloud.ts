import { useCallback, useEffect, useRef, useState } from 'react';
import { pieces, voiceFor } from './speech';

const RATE = 1.2;
/** Slower than any voice, so this only ends a reading that the browser forgot about. */
const longest = (parts: string[]) => 6000 + parts.join('').length * 120;

const findVoice = (lang: string) =>
  window.speechSynthesis?.getVoices().find((voice) => voice.lang.replace('_', '-') === lang);

export function useReadAloud() {
  const [speaking, setSpeaking] = useState(false);
  /** Chrome, Edge and phones bring a Hindi voice. Brave on Windows does not. */
  const [hasHindi, setHasHindi] = useState(false);
  /** Events from a stopped reading arrive late; the turn number tells them apart. */
  const turn = useRef(0);
  const timer = useRef(0);
  /** Chrome forgets a sentence nobody holds on to, and then never says that it ended. */
  const saying = useRef<SpeechSynthesisUtterance[]>([]);

  const stop = useCallback(() => {
    turn.current++;
    clearTimeout(timer.current);
    window.speechSynthesis?.cancel();
    setSpeaking(false);
  }, []);

  useEffect(() => {
    const synth = window.speechSynthesis;
    const look = () => setHasHindi(Boolean(findVoice('hi-IN')));
    look(); // the list loads in the background, so ask for it early
    synth?.addEventListener?.('voiceschanged', look);
    return () => {
      synth?.removeEventListener?.('voiceschanged', look);
      stop();
    };
  }, [stop]);

  const speak = useCallback(
    /** `onDone` is called at the end, but not after `stop`. */
    (text: string, onDone: () => void) => {
      const synth = window.speechSynthesis;
      // An English voice cannot read Hindi script. Without a Hindi one, those words stay on screen only.
      const parts = pieces(text).filter((part) => voiceFor(part) !== 'hi-IN' || findVoice('hi-IN'));
      if (!synth || !parts.length) return onDone();
      stop();
      const mine = turn.current;
      const done = () => {
        if (turn.current !== mine) return;
        stop();
        onDone();
      };
      saying.current = parts.map((part, i) => {
        const utterance = new SpeechSynthesisUtterance(part);
        utterance.lang = voiceFor(part);
        utterance.voice = findVoice(utterance.lang) ?? null;
        utterance.rate = RATE;
        if (i === parts.length - 1) utterance.onend = utterance.onerror = done;
        synth.speak(utterance);
        return utterance;
      });
      timer.current = window.setTimeout(done, longest(parts));
      setSpeaking(true);
    },
    [stop],
  );

  return { speaking, hasHindi, speak, stop };
}
