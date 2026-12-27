import { afterEach, describe, expect, it, vi } from 'vitest';
import type { ChatItem } from '../chatReducer';
import { pieces, recognitionClass, speakable, spokenReply, voiceFor, voiceProblem } from './speech';

describe('which browsers can listen', () => {
  afterEach(() => vi.unstubAllGlobals());
  const Speech = class {};

  it('uses the speech class where it works, but not in Brave, where it always fails', () => {
    vi.stubGlobal('window', { webkitSpeechRecognition: Speech });
    vi.stubGlobal('navigator', {});
    expect(recognitionClass()).toBe(Speech);
    vi.stubGlobal('navigator', { brave: {} });
    expect(recognitionClass()).toBeNull();
  });
});

describe('voice words', () => {
  it('reads prices as words and drops formatting', () => {
    expect(speakable('I added **Veg Biryani**, ₹1,240.')).toBe('I added Veg Biryani, 1,240 rupees.');
    expect(speakable('Share this: https://twiggy.example/group/x1')).toBe('Share this: the link on your screen');
    expect(speakable('Total ₹156, arriving soon.')).toBe('Total 156 rupees, arriving soon.');
  });

  it('splits replies and picks a voice by script', () => {
    expect(pieces('Added it. It is hot.\nकर दूँ? Say yes!')).toEqual(['Added it. It is hot.', 'कर दूँ?', 'Say yes!']);
    expect(pieces(`${'Long '.repeat(32)}one. Next.`)).toHaveLength(2);
    expect(voiceFor('कर दूँ?')).toBe('hi-IN');
    expect(voiceFor('Shall I order it?')).toBe('en-IN');
  });

  it('reads only what arrived after the spoken message, then the total if the reply left it out', () => {
    const reply = (text: string) =>
      [
        { key: 1, kind: 'assistant', text: 'Old reply.' },
        { key: 2, kind: 'user', text: 'show my bill' },
        { key: 3, kind: 'preview', preview: { cart: { total: 262 } } },
        { key: 4, kind: 'assistant', text },
      ] as unknown as ChatItem[];
    expect(spokenReply(reply('Here is your bill.'), 1)).toBe(
      'Here is your bill.\nThat comes to 262 rupees. Shall I order it?',
    );
    expect(spokenReply(reply('It is ₹262. Shall I order?'), 1)).toBe('It is 262 rupees. Shall I order?');
    expect(spokenReply(reply('यह रहा आपका बिल।'), 1)).toBe('यह रहा आपका बिल।\nकुल 262 रुपये। ऑर्डर कर दूँ?');
    expect(spokenReply(reply('कुल ₹262 है। कर दूँ?'), 1)).toBe('कुल 262 रुपये है। कर दूँ?');
  });

  it('explains a blocked microphone and stays quiet when the person cancels', () => {
    expect(voiceProblem('not-allowed')).toContain('allow the microphone');
    expect(voiceProblem('service-not-allowed')).toContain('allow the microphone');
    expect(voiceProblem('aborted')).toBeNull();
  });
});
