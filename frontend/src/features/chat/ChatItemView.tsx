import { CircleCheck, ShieldAlert, TriangleAlert } from 'lucide-react';
import { Bill } from '../../components/Bill';
import { Button } from '../../components/Button';
import { GenieMark } from '../../components/GenieMark';
import { Notice } from '../../components/States';
import { rupees } from '../../lib/format';
import styles from './Chat.module.css';
import type { ChatItem } from './chatReducer';
import { DishOptions } from './DishOptions';
import { OrderCard } from './OrderCard';
import { RichText } from './RichText';
import { ToolTrace } from './ToolTrace';

interface ItemProps {
  item: ChatItem;
  answerable: boolean;
  /** The cart no longer matches this bill. */
  stale?: boolean;
  busy: boolean;
  onSay: (message: string, dishId?: string) => void;
}

export function ChatItemView({ item, answerable, stale, busy, onSay }: ItemProps) {
  switch (item.kind) {
    case 'user':
      return (
        <div className={styles.user}>
          <span className="visually-hidden">You said: </span>
          {item.text}
        </div>
      );
    case 'assistant':
      return (
        <div className={styles.assistant}>
          <GenieMark size={36} />
          <div className={styles.bubble}>
            <span className="visually-hidden">Genie said: </span>
            <RichText text={item.text} />
          </div>
        </div>
      );
    case 'tools':
      return <ToolTrace steps={item.steps} />;
    case 'preview': {
      const { cart, delivery_address, eta_minutes, warnings, second_ask } = item.preview;
      return (
        <div className={styles.card}>
          {second_ask && (
            <Notice tone="warn" icon={<ShieldAlert aria-hidden size={28} />}>
              <p>
                <strong>Please check once more. Nothing is ordered yet.</strong>
              </p>
            </Notice>
          )}
          <Bill cart={cart} address={delivery_address} etaMinutes={eta_minutes} warnings={warnings}>
            {answerable && stale ? (
              <Notice tone="warn">
                <p>Your cart changed after this bill was made, so it can’t be used.</p>
                <Button variant="secondary" onClick={() => onSay('Show my bill')}>
                  Show the new bill
                </Button>
              </Notice>
            ) : answerable ? (
              <>
                <Button wide large onClick={() => onSay('Yes, order')} icon={<CircleCheck aria-hidden size={24} />}>
                  Yes, order
                </Button>
                <p className={styles.hint}>Total {rupees(cart.total)}. Nothing is ordered until you say yes.</p>
              </>
            ) : (
              <p className={styles.hint}>This bill has been answered or replaced.</p>
            )}
          </Bill>
        </div>
      );
    }
    case 'options':
      return <DishOptions title={item.title} dishes={item.dishes} disabled={busy} onPick={(dish) => onSay(dish.name, dish.dish_id)} />;
    case 'order':
      return <OrderCard order={item.order} />;
    case 'error':
      return (
        <div className={styles.card}>
          <Notice tone="error" icon={<TriangleAlert aria-hidden size={24} />}>
            <p>{item.message}</p>
            {item.retry && (
              <Button variant="secondary" onClick={() => onSay(item.retry!)}>
                Ask again
              </Button>
            )}
          </Notice>
        </div>
      );
  }
}
