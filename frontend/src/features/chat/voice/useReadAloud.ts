import { useCallback, useEffect, useRef, useState } from 'react';
import { sentences, voiceFor } from './speech';

export function useReadAloud() {
  const [speaking, setSpeaking] = useState(false);
  /** Events from a stopped reading arrive late; the turn number tells them apart. */
  const turn = useRef(0);

  const stop = useCallback(() => {
    turn.current++;
    window.speechSynthesis?.cancel();
    setSpeaking(false);
  }, []);

  useEffect(() => stop, [stop]);

  const speak = useCallback(
    (text: string) => {
      const synth = window.speechSynthesis;
      const parts = sentences(text);
      if (!synth || !parts.length) return;
      stop();
      const mine = turn.current;
      const voices = synth.getVoices();
      parts.forEach((part, i) => {
        const utterance = new SpeechSynthesisUtterance(part);
        utterance.lang = voiceFor(part);
        const voice = voices.find((v) => v.lang.replace('_', '-') === utterance.lang);
        if (voice) utterance.voice = voice;
        const ended = () => {
          if (turn.current === mine && i === parts.length - 1) setSpeaking(false);
        };
        utterance.onend = ended;
        utterance.onerror = ended;
        synth.speak(utterance);
      });
      setSpeaking(true);
    },
    [stop],
  );

  return { speaking, speak, stop };
}
