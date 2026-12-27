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
  'no-speech': 'We didn’t hear anything. Tap the microphone to try again, or type instead.',
  network: 'This browser couldn’t reach its speech service. Try Twiggy in Google Chrome, or type instead.',
  offline: 'We couldn’t reach Twiggy. Check your internet, or type instead.',
  busy: 'Voice is resting for a moment. Try again shortly, or type instead.',
  'language-not-supported': 'This browser can’t understand that language. Choose the other one, or type instead.',
};
PROBLEMS['service-not-allowed'] = PROBLEMS['not-allowed']!;

/** Null when there is nothing to tell: the person stopped it themselves. */
export function voiceProblem(code: string): string | null {
  if (code === 'aborted') return null;
  return PROBLEMS[code] ?? 'Voice didn’t work just now. Tap the microphone to try again, or type instead.';
}

const inHindi = (text: string) => /[\u0900-\u097F]/.test(text);

/** Text as it should be heard: no formatting marks, and prices as words. */
export function speakable(text: string): string {
  return text
    .replace(/https?:\/\/\S+/g, inHindi(text) ? 'स्क्रीन पर दिया लिंक' : 'the link on your screen')
    .replace(/[*_`#]/g, '')
    .replace(/^\s*[-•]\s+/gm, '')
    .replace(/₹\s?(\d+(?:,\d+)*(?:\.\d+)?)/g, inHindi(text) ? '$1 रुपये' : '$1 rupees') // a comma after the price stays put
    .trim();
}

/** A Hindi voice for Devanagari; Hinglish written in English letters sounds better in Indian English. */
export const voiceFor = (sentence: string): VoiceLang => (inHindi(sentence) ? 'hi-IN' : 'en-IN');

/** Some browsers cut off one long utterance, and all of them pause between two. So: few pieces, none too long. */
export function pieces(text: string): string[] {
  const all: string[] = [];
  for (const sentence of text.split(/(?<=[.!?।])\s+|\n+/).map((part) => part.trim())) {
    const last = all.at(-1);
    if (!sentence) continue;
    if (last && voiceFor(last) === voiceFor(sentence) && last.length + sentence.length < 160) {
      all[all.length - 1] = `${last} ${sentence}`;
    } else all.push(sentence);
  }
  return all;
}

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
  if (total === null || new RegExp(`(?<!\\d)${total} (?:rupees|रुपये)`).test(reply.replace(/,/g, ''))) return reply;
  const ask = inHindi(reply) ? `कुल ${total} रुपये। ऑर्डर कर दूँ?` : `That comes to ${total} rupees. Shall I order it?`;
  return [reply, ask].filter(Boolean).join('\n');
}
