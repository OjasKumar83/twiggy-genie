import { CircleCheck, ShieldAlert } from 'lucide-react';
import type { ChatPreview } from '../../api/chat';
import { Bill } from '../../components/Bill';
import { Button } from '../../components/Button';
import { Notice } from '../../components/States';
import { rupees } from '../../lib/format';
import { cartSignature, useCart } from '../cart/useCart';
import { groupBasket } from '../groups/group';
import { useOpenGroups } from '../groups/useGroup';
import styles from './Chat.module.css';

interface Props {
  preview: ChatPreview;
  answerable: boolean;
  onSay: (message: string) => void;
}

/** A bill from Genie, for the cart or for a group order the user hosts. */
export function ChatBill({ preview, answerable, onSay }: Props) {
  const { cart: bill, delivery_address, eta_minutes, warnings, second_ask } = preview;
  const { data: cart } = useCart();
  const matches = (basket: Parameters<typeof cartSignature>[0]) => cartSignature(basket) === cartSignature(bill);

  // A bill that is not for the cart is either for the group, or out of date.
  const other = answerable && cart !== undefined && !matches(cart);
  const groups = useOpenGroups(other);
  const group = groups.data?.find((one) => one.is_host && one.restaurant_id === bill.restaurant_id);
  const checking = other && groups.isPending;
  const stale = other && !checking && !(group && matches(groupBasket(group)));

  return (
    <div className={styles.card}>
      {second_ask && (
        <Notice tone="warn" icon={<ShieldAlert aria-hidden size={28} />}>
          <p>
            <strong>Please check once more. Nothing is ordered yet.</strong>
          </p>
        </Notice>
      )}
      <Bill cart={bill} address={delivery_address} etaMinutes={eta_minutes} warnings={warnings}>
        {stale ? (
          <Notice tone="warn">
            <p>{group ? 'The group order' : 'Your cart'} changed after this bill was made, so it can’t be used.</p>
            <Button variant="secondary" onClick={() => onSay(group ? 'Show the group bill' : 'Show my bill')}>
              Show the new bill
            </Button>
          </Notice>
        ) : answerable ? (
          <>
            <Button wide large busy={checking} onClick={() => onSay('Yes, order')} icon={<CircleCheck aria-hidden size={24} />}>
              Yes, order
            </Button>
            <p className={styles.hint}>Total {rupees(bill.total)}. Nothing is ordered until you say yes.</p>
          </>
        ) : (
          <p className={styles.hint}>This bill has been answered or replaced.</p>
        )}
      </Bill>
    </div>
  );
}
