import { useCallback, useEffect, useRef, useState } from 'react';
import { hear } from '../../../api/chat';
import { ApiError } from '../../../api/http';
import { canRecord, startRecording } from './recorder';
import { type Recognition, recognitionClass, voiceProblem, type VoiceLang } from './speech';

/** Phones give the microphone to one listener at a time, so there we only record. */
const ON_PHONE = /Android|iPhone|iPad/i;

interface Turn {
  finish: () => void;
  cancel: () => void;
}

/**
 * One spoken message at a time. We record it and our server turns it into text, so it works in every modern
 * browser. Where the browser has its own speech service, that shows the words live and is the backup.
 */
export function useSpeechInput(onText: (text: string) => void) {
  const [supported] = useState(() => canRecord() || recognitionClass() !== null);
  const [phase, setPhase] = useState<'off' | 'listening' | 'understanding'>('off');
  const [transcript, setTranscript] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  const turn = useRef<Turn | null>(null);
  const context = useRef<AudioContext | null>(null);
  const deliver = useRef(onText);
  useEffect(() => {
    deliver.current = onText;
  });

  const cancel = useCallback(() => {
    const current = turn.current;
    turn.current = null; // its remaining events are ignored
    current?.cancel();
    setPhase('off');
    setTranscript('');
  }, []);

  useEffect(
    () => () => {
      cancel();
      void context.current?.close();
      context.current = null;
    },
    [cancel],
  );

  /** `quietly`: Genie opened the microphone itself, so silence just ends the conversation. */
  const start = useCallback((lang: VoiceLang, quietly = false) => {
    if (turn.current) return;
    let recording: Turn | null = null;
    let recognition: Recognition | null = null;
    let words = '';
    let browserProblem: string | null = null;
    const request = new AbortController();
    const mine: Turn = {
      finish: () => (recording ? recording.finish() : recognition?.stop()),
      cancel: () => {
        request.abort();
        recording?.cancel();
        recognition?.abort();
      },
    };
    const current = () => turn.current === mine;
    const end = (text: string, code: string | null) => {
      if (!current()) return;
      turn.current = null;
      recognition?.abort();
      setPhase('off');
      setTranscript('');
      if (text.trim()) deliver.current(text.trim().slice(0, 1000));
      else if (!(quietly && code === 'no-speech')) setProblem(voiceProblem(code ?? 'unknown'));
    };

    /** The browser's own service. Alone it ends the turn; next to a recording it only shows the words. */
    const askBrowser = (alone: boolean) => {
      const Speech = recognitionClass();
      if (!Speech) return false;
      recognition = new Speech();
      recognition.lang = lang;
      recognition.continuous = !alone;
      recognition.interimResults = true;
      recognition.onresult = (event) => {
        if (!current()) return;
        words = Array.from(event.results, (result) => result[0]?.transcript ?? '').join('');
        setTranscript(words);
      };
      recognition.onerror = (event) => {
        browserProblem = event.error;
      };
      recognition.onend = () => {
        if (alone) end(browserProblem ? '' : words, browserProblem ?? 'no-speech'); // never send half a sentence
      };
      try {
        recognition.start();
      } catch {
        recognition = null;
      }
      return recognition !== null;
    };

    const understand = async (clip: Blob | null) => {
      if (!current()) return;
      if (!clip) return end('', 'no-speech');
      setPhase('understanding');
      try {
        end((await hear(clip, lang === 'hi-IN' ? 'hi' : 'en', request.signal)) || words, 'no-speech');
      } catch (error) {
        end(words, error instanceof ApiError && error.status === 0 ? 'offline' : 'busy');
      }
    };

    const record = async () => {
      // Made on the first tap and kept: some browsers only allow it to start from a tap.
      const audio = (context.current ??= new AudioContext());
      void audio.resume();
      let stream: MediaStream;
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        });
      } catch (error) {
        const missing = error instanceof DOMException && error.name === 'NotFoundError';
        return end('', missing ? 'audio-capture' : 'not-allowed');
      }
      if (!current()) return stream.getTracks().forEach((track) => track.stop());
      recording = startRecording(audio, stream, (clip) => void understand(clip));
      if (!ON_PHONE.test(navigator.userAgent)) askBrowser(false);
    };

    turn.current = mine;
    setProblem(null);
    setTranscript('');
    setPhase('listening');
    if (canRecord()) void record();
    else if (!askBrowser(true)) end('', null);
  }, []);

  return {
    supported,
    phase,
    transcript,
    problem,
    start,
    /** Finish now and send what was heard. */
    finish: () => turn.current?.finish(),
    cancel,
    clearProblem: useCallback(() => setProblem(null), []),
  };
}
