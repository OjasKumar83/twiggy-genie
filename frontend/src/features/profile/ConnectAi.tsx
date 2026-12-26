import { useMutation, useQueryClient } from '@tanstack/react-query';
import { KeyRound, ShieldAlert, Unplug } from 'lucide-react';
import { useState } from 'react';
import { createMcpToken, revokeTokens } from '../../api/auth';
import { Button } from '../../components/Button';
import { Dialog } from '../../components/Dialog';
import { Notice } from '../../components/States';
import { useToast } from '../../components/Toast';
import { friendlyError } from '../../lib/messages';
import { CopyRow } from './CopyRow';
import styles from './Profile.module.css';

const command = (url: string, token: string) =>
  `claude mcp add --transport http twiggy ${url} --header "Authorization: Bearer ${token}"`;

const short = (token: string) => `${token.slice(0, 8)}…${token.slice(-4)}`;

export function ConnectAi() {
  const create = useMutation({ mutationFn: createMcpToken });
  const data = create.data;
  const queryClient = useQueryClient();
  const toast = useToast();
  const [asking, setAsking] = useState(false);
  const revoke = useMutation({
    mutationFn: revokeTokens,
    onSuccess: (user) => {
      queryClient.setQueryData(['me'], user);
      create.reset(); // the key on screen no longer works
      toast('All AI apps are disconnected. Other devices are signed out.');
    },
    onSettled: () => setAsking(false),
  });

  return (
    <section className={styles.card} aria-labelledby="connect-title">
      <h2 id="connect-title">Connect Claude or another AI</h2>
      <p>Let your own AI assistant search menus and order for you, with your diet and allergies applied.</p>
      <Notice tone="warn" icon={<ShieldAlert aria-hidden size={26} />}>
        <p>
          <strong>Keep the key private.</strong> Anyone who has it can see your profile and order in your name. It
          works for 30 days. If it gets out, press “Disconnect all AI apps”.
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
      {revoke.isError && <Notice tone="error">{friendlyError(revoke.error)}</Notice>}
      <div>
        <Button variant="danger" onClick={() => setAsking(true)} icon={<Unplug aria-hidden size={22} />}>
          Disconnect all AI apps
        </Button>
      </div>
      <Dialog open={asking} onClose={() => setAsking(false)} title="Disconnect all AI apps?">
        <div className={styles.ask}>
          <p>
            Every AI app you connected stops working, and your other phones and computers are signed out. You stay
            signed in here.
          </p>
          <Button wide onClick={() => setAsking(false)}>
            Keep them connected
          </Button>
          <Button wide variant="danger" busy={revoke.isPending} onClick={() => revoke.mutate()}>
            Yes, disconnect all
          </Button>
        </div>
      </Dialog>
    </section>
  );
}
