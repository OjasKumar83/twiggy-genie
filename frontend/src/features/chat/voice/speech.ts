/** The browser's Web Speech API, and the words we show and say around it. */

import type { ChatItem } from '../chatReducer';

export const VOICE_LANGS = [
  { id: 'en-IN', label: 'English (India)' },
  { id: 'hi-IN', label: 'Hindi / Hinglish' },
] as const;

export type VoiceLang = (typeof VOICE_LANGS)[number]['id'];

// TypeScript's DOM library does not describe speech recognition, so this covers the part we use.
export interface Recognition {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
}

type RecognitionConstructor = new () => Recognition;

/** Null when this browser cannot turn speech into text. */
export function recognitionClass(): RecognitionConstructor | null {
  // Brave has the class but not the online service behind it, so every try ends in a "network" error.
  if ('brave' in navigator) return null;
  const w = window as unknown as {
    SpeechRecognition?: RecognitionConstructor;
    webkitSpeechRecognition?: RecognitionConstructor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

const PROBLEMS: Record<string, string> = {
  'not-allowed':
    'The microphone is blocked. To talk, allow the microphone using the icon beside the web address. Or type instead.',
  'audio-capture': 'We couldn’t find a microphone. Check that one is connected, or type instead.',
  'no-speech': 'We didn’t hear anything. Press Speak and try again, or type instead.',
  network: 'This browser couldn’t reach its speech service. Try Twiggy in Google Chrome, or type instead.',
  'language-not-supported': 'This browser can’t understand that language. Choose the other one, or type instead.',
};
PROBLEMS['service-not-allowed'] = PROBLEMS['not-allowed']!;

/** Null when there is nothing to tell: the person stopped it themselves. */
export function voiceProblem(code: string): string | null {
  if (code === 'aborted') return null;
  return PROBLEMS[code] ?? 'Voice didn’t work just now. Press Speak to try again, or type instead.';
}

/** Text as it should be heard: no formatting marks, and prices as words. */
export function speakable(text: string): string {
  return text
    .replace(/https?:\/\/\S+/g, 'the link on your screen')
    .replace(/[*_`#]/g, '')
    .replace(/^\s*[-•]\s+/gm, '')
    .replace(/₹\s?(\d+(?:,\d+)*(?:\.\d+)?)/g, '$1 rupees') // a comma after the price stays put
    .trim();
}

/** Short pieces, because some browsers cut off one long utterance. */
export const sentences = (text: string): string[] =>
  text
    .split(/(?<=[.!?।])\s+|\n+/)
    .map((part) => part.trim())
    .filter(Boolean);

/** A Hindi voice for Devanagari; Hinglish written in English letters sounds better in Indian English. */
export const voiceFor = (sentence: string): VoiceLang => (/[\u0900-\u097F]/.test(sentence) ? 'hi-IN' : 'en-IN');

/** What to read out for everything that arrived after the item with key `after`. */
export function spokenReply(items: ChatItem[], after: number): string {
  const parts: string[] = [];
  let total: number | null = null;
  for (const item of items) {
    if (item.key <= after) continue;
    if (item.kind === 'assistant') parts.push(item.text);
    if (item.kind === 'error') parts.push(item.message);
    if (item.kind === 'preview') total = item.preview.cart.total;
  }
  const reply = speakable(parts.join('\n'));
  // The bill arrives before the words about it. Mention it last, and only if they left the total out.
  if (total === null || reply.replace(/,/g, '').includes(`${total} rupees`)) return reply;
  return [reply, `The bill is on screen. The total is ${total} rupees.`].filter(Boolean).join('\n');
}
