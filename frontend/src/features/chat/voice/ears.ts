/** Decides from the loudness of the microphone whether somebody spoke, and when they finished. */

const VOICE_MS = 180; // a short "yes" is about 300
const PAUSE_MS = 1300;
const PATIENCE_MS = 8000;
const LONGEST_MS = 20_000;
/** The quietest sound that can count as a voice, on a scale from 0 to 1. */
const QUIETEST_VOICE = 0.012;
/** The first moment tells how noisy the room is. If somebody is already talking, this keeps it reasonable. */
const LOUDEST_ROOM = 0.02;

export interface Ears {
  total: number;
  voiced: number;
  quiet: number;
  /** How loud the room is by itself. */
  room: number;
}

export const freshEars = (): Ears => ({ total: 0, voiced: 0, quiet: 0, room: LOUDEST_ROOM });

export function hearLevel(ears: Ears, level: number, ms: number): Ears {
  // The room gets quieter at once and louder slowly. Speech has tiny gaps, so it never becomes "the room".
  const room = level < ears.room ? level : ears.room + (level - ears.room) * Math.min(1, ms / 20_000);
  const voice = level > Math.max(QUIETEST_VOICE, room * 3);
  return {
    total: ears.total + ms,
    voiced: ears.voiced + (voice ? ms : 0),
    quiet: voice ? 0 : ears.quiet + ms,
    room,
  };
}

export const heardVoice = (ears: Ears) => ears.voiced >= VOICE_MS;

export const isFinished = (ears: Ears) =>
  ears.total >= LONGEST_MS || (heardVoice(ears) ? ears.quiet >= PAUSE_MS : ears.total >= PATIENCE_MS);

/** Loudness of one moment of sound: the root mean square of its samples. */
export const loudness = (samples: Float32Array) =>
  Math.sqrt(samples.reduce((sum, sample) => sum + sample * sample, 0) / samples.length);
