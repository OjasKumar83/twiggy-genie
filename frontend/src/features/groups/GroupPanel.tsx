import { useQueryClient } from '@tanstack/react-query';
import { ArrowRight } from 'lucide-react';
import { useState } from 'react';
import { getGroup, previewGroup } from '../../api/groups';
import type { Group } from '../../api/types';
import { Button } from '../../components/Button';
import { Dialog } from '../../components/Dialog';
import { Notice } from '../../components/States';
import { firstName, rupees } from '../../lib/format';
import cart from '../cart/Cart.module.css';
import { CheckoutProblem, ReviewBill } from '../cart/ReviewBill';
import { Totals } from '../cart/Totals';
import { useCheckout } from '../cart/useCheckout';
import { groupBasket } from './group';
import styles from './Group.module.css';
import { People } from './People';
import { type GroupActions, groupKey } from './useGroup';

interface Props {
  group: Group;
  actions: GroupActions;
}

/** Everybody's dishes, beside the menu or in a drawer. The host also orders from here. */
export function GroupPanel({ group, actions }: Props) {
  return group.is_host ? <HostPanel group={group} actions={actions} /> : <GuestPanel group={group} actions={actions} />;
}

function GuestPanel({ group, actions }: Props) {
  const host = firstName(group.host_name);
  const me = group.people.find((person) => person.is_you);
  return (
    <div className={cart.panel}>
      <People group={group} actions={actions} />
      <div className={cart.foot}>
        <Totals bill={group} />
        <p className={cart.note}>
          {me ? `${host} places the order. You owe ${host} ${rupees(me.share)}.` : `Pick a dish to join. ${host} places the order for everyone.`}
        </p>
      </div>
    </div>
  );
}

function HostPanel({ group, actions }: Props) {
  const queryClient = useQueryClient();
  const [closing, setClosing] = useState(false);
  const key = groupKey(group.group_id);
  const checkout = useCheckout(groupBasket(group), {
    basketKey: key,
    preview: async () => {
      const bill = await previewGroup(group.group_id);
      // The bill may include a dish added a second ago, so the list beside it must be as new.
      queryClient.setQueryData(key, await getGroup(group.group_id));
      return bill;
    },
  });

  if (checkout.review) return <ReviewBill checkout={checkout} review={checkout.review} backLabel="Go back to the group" />;

  const empty = !group.people.some((person) => person.items.length);
  return (
    <div className={cart.panel}>
      <People group={group} actions={actions} />
      <div className={cart.foot}>
        <Totals bill={group} offer={empty ? null : group.offer} busy={actions.busy} onOffer={actions.setOffer} />
        {checkout.outdated && (
          <Notice tone="warn">
            <p role="alert">The dishes changed while you were looking at the bill. Nothing is ordered yet. Please check it again.</p>
          </Notice>
        )}
        <CheckoutProblem checkout={checkout} />
        <Button wide large onClick={checkout.check} busy={checkout.checking} disabled={empty}>
          Check our order <ArrowRight aria-hidden size={22} className={cart.inline} />
        </Button>
        <p className={cart.note}>You will see the full bill before anything is ordered.</p>
        <Button variant="quiet" className={styles.end} onClick={() => setClosing(true)}>
          Close without ordering
        </Button>
      </div>
      <Dialog open={closing} onClose={() => setClosing(false)} title="Close this group order?">
        <div className={cart.ask}>
          <p>Nobody can add dishes any more, and nothing is ordered.</p>
          <Button wide onClick={() => setClosing(false)}>
            Keep it open
          </Button>
          <Button wide variant="danger" busy={actions.busy} onClick={actions.close}>
            Yes, close it
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
