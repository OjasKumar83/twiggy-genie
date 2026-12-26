import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, CircleCheck, FastForward, MapPin, Radio } from 'lucide-react';
import { useState } from 'react';
import { useLocation, useParams } from 'react-router';
import { cancelOrder, getOrder } from '../../api/orders';
import { Button, LinkButton } from '../../components/Button';
import { Dialog } from '../../components/Dialog';
import { ErrorState, Loading, Notice } from '../../components/States';
import { clockTime, dayAndTime, rupees } from '../../lib/format';
import { SPICE_LABELS } from '../../lib/labels';
import { friendlyError } from '../../lib/messages';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import styles from './Orders.module.css';
import { FINAL, STATUS } from './status';
import { StatusSteps } from './StatusSteps';
import { useOrderStream } from './useOrderStream';

export function OrderPage() {
  const { orderId = '' } = useParams();
  const justPlaced = (useLocation().state as { justPlaced?: boolean } | null)?.justPlaced;
  const queryClient = useQueryClient();
  const [asking, setAsking] = useState(false);
  const query = useQuery({ queryKey: ['order', orderId], queryFn: () => getOrder(orderId) });
  const order = query.data;
  const active = Boolean(order && !FINAL.includes(order.status));
  const stream = useOrderStream(orderId, active);
  useDocumentTitle(order ? STATUS[order.status].short : 'Your order');

  const cancel = useMutation({
    mutationFn: () => cancelOrder(orderId),
    onSuccess: (cancelled) => {
      queryClient.setQueryData(['order', orderId], cancelled);
      void queryClient.invalidateQueries({ queryKey: ['orders'] });
    },
    onSettled: () => setAsking(false),
  });

  const back = (
    <div>
      <LinkButton to={PATHS.orders} variant="quiet" icon={<ArrowLeft aria-hidden size={22} />}>
        All orders
      </LinkButton>
    </div>
  );

  if (query.isPending) return <Loading label="Finding your order…" cards={2} />;
  if (query.isError && !order) {
    return (
      <>
        {back}
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      </>
    );
  }
  if (!order) return null;

  const { headline, next } = STATUS[order.status];
  const due = new Date(new Date(order.placed_at).getTime() + order.eta_minutes * 60_000);

  return (
    <div className={styles.page}>
      {back}
      {justPlaced && active && (
        <Notice tone="success" icon={<CircleCheck aria-hidden size={24} />}>
          <strong>Done! Your order is in.</strong> This page updates by itself.
        </Notice>
      )}
      <section className={styles.status} aria-labelledby="order-status">
        <div aria-live="polite">
          <h1 id="order-status">{headline}</h1>
          <p className={styles.next}>{next}</p>
        </div>
        {active && (
          <p className={styles.eta}>
            Expected by <strong>{clockTime(due)}</strong> (about {order.eta_minutes} minutes after ordering)
          </p>
        )}
        {order.status !== 'CANCELLED' && (
          <>
            <p className={styles.demo}>
              <FastForward aria-hidden size={22} />
              This is a demo: tracking runs much faster than real life and shows “Delivered” after about 4
              minutes.
            </p>
            <StatusSteps status={order.status} />
          </>
        )}
        {active && (
          <p className={styles.live} data-state={stream}>
            <Radio aria-hidden size={20} />
            {stream === 'live' ? 'Updating live' : stream === 'off' ? 'Live updates stopped.' : 'Connecting to live updates…'}
            {stream === 'off' && (
              <Button variant="quiet" onClick={() => void query.refetch()}>
                Check again
              </Button>
            )}
          </p>
        )}
      </section>

      <section className={styles.card} aria-labelledby="order-items">
        <h2 id="order-items">{order.restaurant_name}</h2>
        <p className={styles.soft}>Ordered {dayAndTime(order.placed_at)}</p>
        <ul className={styles.items}>
          {order.items.map((line) => (
            <li key={line.dish_id}>
              <span>
                <strong>{line.quantity} ×</strong> {line.name}
                {line.spice_level != null && <span className={styles.soft}> · {SPICE_LABELS[line.spice_level]}</span>}
              </span>
              <span>{rupees(line.line_total)}</span>
            </li>
          ))}
        </ul>
        {order.discount > 0 && (
          <dl className={styles.sums}>
            <div>
              <dt>Food</dt>
              {/* Orders carry no subtotal, so it is the two server amounts put back together. */}
              <dd>{rupees(order.total + order.discount)}</dd>
            </div>
            <div className={styles.saved}>
              <dt>Offer</dt>
              <dd>−{rupees(order.discount)}</dd>
            </div>
          </dl>
        )}
        <p className={styles.total}>
          <span>{order.discount > 0 ? 'To pay' : 'Total'}</span>
          <span>{rupees(order.total)}</span>
        </p>
        <p className={styles.address}>
          <MapPin aria-hidden size={22} />
          <span>
            <strong>Deliver to:</strong> {order.delivery_address}
          </span>
        </p>
      </section>

      {cancel.isError && <Notice tone="error">{friendlyError(cancel.error)}</Notice>}
      {order.can_cancel && (
        <div className={styles.cancel}>
          <Button variant="danger" onClick={() => setAsking(true)}>
            Cancel this order
          </Button>
          <p className={styles.soft}>You can cancel until cooking starts.</p>
        </div>
      )}
      {!active && (
        <div>
          <LinkButton to={PATHS.home}>Order something else</LinkButton>
        </div>
      )}

      <Dialog open={asking} onClose={() => setAsking(false)} title="Cancel this order?">
        <div className={styles.ask}>
          <p>
            Your {rupees(order.total)} order from {order.restaurant_name} will not be delivered.
          </p>
          <Button wide onClick={() => setAsking(false)}>
            Keep my order
          </Button>
          <Button wide variant="danger" busy={cancel.isPending} onClick={() => cancel.mutate()}>
            Yes, cancel it
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
