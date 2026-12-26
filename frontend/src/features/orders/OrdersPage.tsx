import { useQuery } from '@tanstack/react-query';
import { listOrders } from '../../api/orders';
import { LinkButton } from '../../components/Button';
import { EmptyState, ErrorState, Loading } from '../../components/States';
import { dayAndTime, rupees } from '../../lib/format';
import { orderPath, PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import styles from './Orders.module.css';
import { FINAL, STATUS } from './status';

export function OrdersPage() {
  useDocumentTitle('Your orders');
  const orders = useQuery({
    queryKey: ['orders'],
    queryFn: listOrders,
    staleTime: 0,
    refetchInterval: (query) => (query.state.data?.some((order) => !FINAL.includes(order.status)) ? 10_000 : false),
  });

  return (
    <div className={styles.page}>
      <h1>Your orders</h1>
      {orders.isPending ? (
        <Loading label="Finding your orders…" cards={3} />
      ) : orders.isError ? (
        <ErrorState error={orders.error} onRetry={() => void orders.refetch()} />
      ) : !orders.data.length ? (
        <EmptyState title="No orders yet">
          <p>When you order, you can follow it here.</p>
          <LinkButton to={PATHS.home}>Find food</LinkButton>
        </EmptyState>
      ) : (
        <ul className={styles.list}>
          {orders.data.map((order) => {
            const { short, Icon } = STATUS[order.status];
            const active = !FINAL.includes(order.status);
            return (
              <li key={order.order_id} className={styles.card}>
                <p className={styles.badge} data-status={order.status}>
                  <Icon aria-hidden size={20} /> {short}
                </p>
                <h2>{order.restaurant_name}</h2>
                <p>{order.items.map((line) => `${line.quantity} × ${line.name}`).join(', ')}</p>
                <p className={styles.soft}>
                  {rupees(order.total)} · {dayAndTime(order.placed_at)}
                </p>
                <div>
                  <LinkButton to={orderPath(order.order_id)} variant={active ? 'primary' : 'secondary'}>
                    {active ? 'Track order' : 'See details'}
                  </LinkButton>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
