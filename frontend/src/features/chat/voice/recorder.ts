/** Records one spoken message. It stops by itself when the person stops talking. */

import { freshEars, hearLevel, heardVoice, isFinished, loudness } from './ears';

const TYPES = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4'];
const STEP_MS = 50;

export const canRecord = () =>
  typeof MediaRecorder !== 'undefined' && typeof AudioContext !== 'undefined' && Boolean(navigator.mediaDevices);

export interface Recording {
  finish: () => void;
  cancel: () => void;
}

/** `onDone` gets the recording, or null if nobody spoke. It is not called after `cancel`. */
export function startRecording(
  context: AudioContext,
  stream: MediaStream,
  onDone: (clip: Blob | null) => void,
): Recording {
  const source = context.createMediaStreamSource(stream);
  const analyser = context.createAnalyser();
  analyser.fftSize = 2048;
  source.connect(analyser);
  const samples = new Float32Array(analyser.fftSize);

  const mimeType = TYPES.find((type) => MediaRecorder.isTypeSupported(type));
  const recorder = new MediaRecorder(stream, { mimeType, audioBitsPerSecond: 32_000 });
  const parts: Blob[] = [];
  let ears = freshEars();
  let last = performance.now();
  let cancelled = false;

  const stop = () => {
    clearInterval(timer);
    if (recorder.state !== 'inactive') recorder.stop();
  };
  recorder.ondataavailable = (event) => parts.push(event.data);
  recorder.onstop = () => {
    clearInterval(timer);
    source.disconnect();
    stream.getTracks().forEach((track) => track.stop()); // turns off the browser's microphone light
    if (!cancelled) onDone(heardVoice(ears) ? new Blob(parts, { type: recorder.mimeType }) : null);
  };
  const timer = setInterval(() => {
    analyser.getFloatTimeDomainData(samples);
    const now = performance.now();
    ears = hearLevel(ears, loudness(samples), now - last);
    last = now;
    if (isFinished(ears)) stop();
  }, STEP_MS);
  recorder.start();

  return {
    finish: stop,
    cancel: () => {
      cancelled = true;
      stop();
    },
  };
}
