import { describe, expect, it } from 'vitest';
import { readSse, type SseMessage } from './sse';

async function parse(...chunks: (string | Uint8Array)[]): Promise<SseMessage[]> {
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(typeof chunk === 'string' ? new TextEncoder().encode(chunk) : chunk);
      }
      controller.close();
    },
  });
  const messages: SseMessage[] = [];
  for await (const message of readSse(stream)) messages.push(message);
  return messages;
}

describe('readSse', () => {
  it('reads named events', async () => {
    expect(await parse('event: text\ndata: {"delta":"Hi"}\n\nevent: done\ndata: {}\n\n')).toEqual([
      { event: 'text', data: '{"delta":"Hi"}' },
      { event: 'done', data: '{}' },
    ]);
  });

  it('copes with chunks cut anywhere, CRLF and comments', async () => {
    expect(await parse(': ping\r\n\r\neve', 'nt: te', 'xt\r', '\ndata: a\r\ndata: b\r\n', '\r\n')).toEqual([
      { event: 'text', data: 'a\nb' },
    ]);
  });

  it('keeps a multi-byte character split across chunks', async () => {
    const bytes = new TextEncoder().encode('data: ₹5\n\n');
    expect(await parse(bytes.slice(0, 7), bytes.slice(7))).toEqual([{ event: 'message', data: '₹5' }]);
  });

  it('drops an unfinished event', async () => {
    expect(await parse('data: half')).toEqual([]);
  });
});
