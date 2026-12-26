import { useQuery } from '@tanstack/react-query';
import { ArrowRight } from 'lucide-react';
import { getOrder } from '../../api/orders';
import type { Order } from '../../api/types';
import { LinkButton } from '../../components/Button';
import { rupees } from '../../lib/format';
import { orderPath } from '../../lib/paths';
import { FINAL, STATUS } from '../orders/status';
import { StatusSteps } from '../orders/StatusSteps';
import { useOrderStream } from '../orders/useOrderStream';
import styles from './Chat.module.css';

/** The placed order inside the chat. It follows the food live until it arrives. */
export function OrderCard({ order: placed }: { order: Order }) {
  const id = placed.order_id;
  const { data: order = placed } = useQuery({ queryKey: ['order', id], queryFn: () => getOrder(id) });
  useOrderStream(id, !FINAL.includes(order.status));
  const { headline, next } = STATUS[order.status];
  return (
    <div className={styles.placed}>
      <h2 role="status">{headline}</h2>
      <p>
        {order.restaurant_name} · {rupees(order.total)}
        {!FINAL.includes(order.status) && ` · about ${order.eta_minutes} min`}
      </p>
      {order.status === 'CANCELLED' ? <p>{next}</p> : <StatusSteps status={order.status} />}
      <LinkButton variant="secondary" to={orderPath(id)}>
        See the order <ArrowRight aria-hidden size={20} style={{ display: 'inline', verticalAlign: '-0.2em' }} />
      </LinkButton>
    </div>
  );
}
