import { useCallback, useEffect, useRef, useState } from 'react';
import { type Recognition, recognitionClass, voiceProblem, type VoiceLang } from './speech';

/** One spoken message at a time: listens, shows the words as they come, then hands them over. */
export function useSpeechInput(onText: (text: string) => void) {
  const [supported] = useState(() => recognitionClass() !== null);
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  const active = useRef<Recognition | null>(null);
  const deliver = useRef(onText);
  useEffect(() => {
    deliver.current = onText;
  });

  const cancel = useCallback(() => {
    const recognition = active.current;
    active.current = null; // its remaining events are ignored
    recognition?.abort();
    setListening(false);
    setTranscript('');
  }, []);

  useEffect(() => cancel, [cancel]);

  const start = useCallback((lang: VoiceLang) => {
    const Speech = recognitionClass();
    if (!Speech || active.current) return;
    const recognition = new Speech();
    recognition.lang = lang;
    recognition.continuous = false;
    recognition.interimResults = true;
    let heard = '';
    let failed = false;
    recognition.onresult = (event) => {
      if (active.current !== recognition) return;
      heard = Array.from(event.results, (result) => result[0]?.transcript ?? '').join('');
      setTranscript(heard);
    };
    recognition.onerror = (event) => {
      if (active.current !== recognition) return;
      failed = true;
      setProblem(voiceProblem(event.error));
    };
    recognition.onend = () => {
      if (active.current !== recognition) return;
      active.current = null;
      setListening(false);
      setTranscript('');
      if (failed) return; // half a sentence must not be sent
      const text = heard.trim().slice(0, 1000);
      if (text) deliver.current(text);
      else setProblem(voiceProblem('no-speech'));
    };
    setProblem(null);
    setTranscript('');
    try {
      recognition.start();
    } catch {
      setProblem(voiceProblem('unknown'));
      return;
    }
    active.current = recognition;
    setListening(true);
  }, []);

  return {
    supported,
    listening,
    transcript,
    problem,
    start,
    /** Finish now and send what was heard. */
    finish: () => active.current?.stop(),
    cancel,
    clearProblem: useCallback(() => setProblem(null), []),
  };
}
