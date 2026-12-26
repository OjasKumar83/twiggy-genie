import { useMutation } from '@tanstack/react-query';
import { KeyRound, ShieldAlert } from 'lucide-react';
import { createMcpToken } from '../../api/auth';
import { Button } from '../../components/Button';
import { Notice } from '../../components/States';
import { friendlyError } from '../../lib/messages';
import { CopyRow } from './CopyRow';
import styles from './Profile.module.css';

const command = (url: string, token: string) =>
  `claude mcp add --transport http twiggy ${url} --header "Authorization: Bearer ${token}"`;

const short = (token: string) => `${token.slice(0, 8)}…${token.slice(-4)}`;

export function ConnectAi() {
  const create = useMutation({ mutationFn: createMcpToken });
  const data = create.data;

  return (
    <section className={styles.card} aria-labelledby="connect-title">
      <h2 id="connect-title">Connect Claude or another AI</h2>
      <p>Let your own AI assistant search menus and order for you, with your diet and allergies applied.</p>
      <Notice tone="warn" icon={<ShieldAlert aria-hidden size={26} />}>
        <p>
          <strong>Keep the key private.</strong> Anyone who has it can see your profile and order in your name. It
          works for 30 days and can’t be switched off early.
        </p>
      </Notice>
      {!data ? (
        <div>
          <Button variant="secondary" busy={create.isPending} onClick={() => create.mutate()} icon={<KeyRound aria-hidden size={22} />}>
            Make my private key
          </Button>
        </div>
      ) : (
        <>
          <CopyRow label="Server address" value={data.mcp_url} />
          <CopyRow label="Private key" value={data.token} shown={short(data.token)} />
          <CopyRow label="Claude Code command" value={command(data.mcp_url, data.token)} shown={command(data.mcp_url, short(data.token))} />
          <div>
            <Button variant="quiet" onClick={() => create.reset()}>
              Hide the key
            </Button>
          </div>
        </>
      )}
      {create.isError && <Notice tone="error">{friendlyError(create.error)}</Notice>}
    </section>
  );
}
