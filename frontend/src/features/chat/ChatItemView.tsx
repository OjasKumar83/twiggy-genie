import { TriangleAlert } from 'lucide-react';
import { Button } from '../../components/Button';
import { GenieMark } from '../../components/GenieMark';
import { Notice } from '../../components/States';
import styles from './Chat.module.css';
import { ChatBill } from './ChatBill';
import type { ChatItem } from './chatReducer';
import { DishOptions } from './DishOptions';
import { OrderCard } from './OrderCard';
import { RichText } from './RichText';
import { ToolTrace } from './ToolTrace';

interface ItemProps {
  item: ChatItem;
  answerable: boolean;
  busy: boolean;
  onSay: (message: string, dishId?: string) => void;
}

export function ChatItemView({ item, answerable, busy, onSay }: ItemProps) {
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
    case 'preview':
      return <ChatBill preview={item.preview} answerable={answerable} onSay={onSay} />;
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
