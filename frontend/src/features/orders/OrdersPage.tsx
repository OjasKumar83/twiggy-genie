import { LinkButton } from '../../components/Button';
import { Plate } from '../../components/Plate';
import { EmptyState, ErrorState, Loading } from '../../components/States';
import { dayAndTime, rupees } from '../../lib/format';
import { orderPath, PATHS } from '../../lib/paths';
import { bestPlate } from '../../lib/plates';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { OpenGroups } from '../groups/OpenGroups';
import { useRoomOf } from '../room/Backdrop';
import styles from './Orders.module.css';
import { isActive, STATUS } from './status';
import { useOrders } from './useOrders';

export function OrdersPage() {
  useDocumentTitle('Your orders');
  const orders = useOrders();
  // The room has the colour of what they ate last.
  useRoomOf(orders.data?.[0] && bestPlate(orders.data[0].items.map((line) => line.name)));

  return (
    <div className={styles.page}>
      <h1>Your orders</h1>
      <OpenGroups />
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
            const active = isActive(order);
            return (
              <li key={order.order_id} className={styles.row}>
                <Plate name={bestPlate(order.items.map((line) => line.name))} className={styles.small} />
                <div className={styles.about}>
                  <p className={styles.badge} data-status={order.status}>
                    <Icon aria-hidden size={16} /> {short}
                  </p>
                  <h2>{order.restaurant_name}</h2>
                  <p>{order.items.map((line) => `${line.quantity} × ${line.name}`).join(', ')}</p>
                  <p className={styles.soft}>
                    {rupees(order.total)} · {dayAndTime(order.placed_at)}
                  </p>
                </div>
                <LinkButton to={orderPath(order.order_id)} variant={active ? 'primary' : 'secondary'}>
                  {active ? 'Track order' : 'See details'}
                </LinkButton>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
