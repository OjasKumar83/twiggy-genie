import { ArrowLeft, ArrowRight } from 'lucide-react';
import { useState } from 'react';
import { useParams } from 'react-router';
import type { Group } from '../../api/types';
import { AddButton } from '../../components/AddControl';
import { LinkButton } from '../../components/Button';
import { Dialog } from '../../components/Dialog';
import { RollingNumber } from '../../components/RollingNumber';
import { ErrorState, Loading, Notice } from '../../components/States';
import { firstName, plural, rupees } from '../../lib/format';
import { orderPath, PATHS } from '../../lib/paths';
import { bestPlate, DEFAULT_TONE, toneFor } from '../../lib/plates';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useMediaQuery } from '../../lib/useMediaQuery';
import { STATUS } from '../orders/status';
import { StatusSteps } from '../orders/StatusSteps';
import type { MenuBasket } from '../restaurant/DishGroupCard';
import { groupDishes } from '../restaurant/groupDishes';
import { Menu, MenuNotes } from '../restaurant/Menu';
import layout from '../restaurant/Restaurant.module.css';
import { useMenu } from '../restaurant/useMenu';
import { Backdrop } from '../room/Backdrop';
import { Stage } from '../table/Stage';
import { dishCount, myQuantity } from './group';
import styles from './Group.module.css';
import { GroupPanel } from './GroupPanel';
import { Invite } from './Invite';
import { People } from './People';
import { Seats } from './Seats';
import { useGroup, useGroupActions } from './useGroup';

/** The page behind a shared link. What it shows depends on whether people are choosing, waiting or done. */
export function GroupPage() {
  const { groupId = '' } = useParams();
  const query = useGroup(groupId);
  useDocumentTitle('Group order');

  if (query.data) {
    return query.data.state === 'open' ? <Choosing key={groupId} group={query.data} /> : <Finished group={query.data} />;
  }
  return (
    <div className={`wrap ${layout.waiting}`}>
      {query.isPending ? (
        <Loading label="Opening the group order…" cards={6} />
      ) : (
        <>
          <Back />
          <ErrorState error={query.error} onRetry={() => void query.refetch()} />
        </>
      )}
    </div>
  );
}

function Choosing({ group }: { group: Group }) {
  const menu = useMenu(group.restaurant_id);
  const actions = useGroupActions(group.group_id);
  const wide = useMediaQuery('(min-width: 68rem)');
  const [open, setOpen] = useState(false);
  const host = firstName(group.host_name);
  const isClosed = menu.data?.restaurant.is_open === false;
  const star = bestPlate(groupDishes(menu.data?.dishes ?? []).map((dish) => dish.name));

  const basket: MenuBasket = {
    hideTime: true,
    quantityOf: (dishId) => myQuantity(group, dishId),
    control: (dish) => {
      const changing = actions.changingDish === dish.dish_id;
      return (
        <AddButton
          key={dish.dish_id}
          dish={dish}
          quantity={myQuantity(group, dish.dish_id)}
          adding={changing}
          changing={actions.busy}
          disabled={isClosed || actions.busy}
          onAdd={(from) => actions.add(dish, from)}
          onChange={(quantity) => actions.setQuantity(dish.dish_id, quantity)}
        />
      );
    },
  };

  return (
    <>
      <Stage tone={star ? toneFor(star) : DEFAULT_TONE} className={styles.stage} underHeader aria-labelledby="group-title">
        <div className={`wrap ${styles.stageInner}`}>
          <Back />
          <Seats people={group.people} dish={star} joinable />
          <div className={styles.words}>
            <h1 id="group-title">{group.is_host ? 'Your group order' : `${host}’s group order`}</h1>
            <p className={styles.lead}>
              {group.is_host
                ? `Everyone picks their own food from ${group.restaurant_name}. You place one order.`
                : `Pick your own food from ${group.restaurant_name}. ${host} places one order for everyone.`}
            </p>
            <Invite group={group} />
          </div>
        </div>
      </Stage>

      <div className={`wrap ${layout.page}`}>
        <Backdrop />
        {isClosed && <Notice tone="warn">This kitchen is closed now, so nothing can be added or ordered.</Notice>}
        {menu.data && <MenuNotes menu={menu.data} />}
        <div className={layout.columns}>
          {menu.data ? (
            <Menu menu={menu.data} basket={basket} />
          ) : menu.isPending ? (
            <Loading label="Opening the menu…" cards={6} />
          ) : (
            <ErrorState error={menu.error} onRetry={() => void menu.refetch()} />
          )}
          {wide && (
            <aside className={layout.cart} aria-labelledby="group-dishes" data-group-target>
              <h2 id="group-dishes">Everyone’s dishes</h2>
              <GroupPanel group={group} actions={actions} />
            </aside>
          )}
        </div>
        {!wide && (
          <button type="button" className={styles.bar} onClick={() => setOpen(true)} data-group-target>
            <span>
              <strong>
                <RollingNumber value={rupees(group.total)} />
              </strong>
              <small>
                {plural(dishCount(group), 'dish', 'dishes')} · {plural(group.people.length, 'person', 'people')}
              </small>
            </span>
            <span className={styles.go}>
              Everyone’s dishes <ArrowRight aria-hidden size={20} />
            </span>
          </button>
        )}
      </div>
      <Dialog open={open && !wide} onClose={() => setOpen(false)} title="Everyone’s dishes" variant="drawer">
        <GroupPanel group={group} actions={actions} />
      </Dialog>
    </>
  );
}

/** After the host has ordered or closed it. Friends can follow the food here, but not see the address. */
function Finished({ group }: { group: Group }) {
  const status = group.order_status;
  const dishes = group.people.flatMap((person) => person.items.map((line) => line.name));
  const star = bestPlate(dishes);
  const me = group.people.find((person) => person.is_you);
  const host = firstName(group.host_name);

  return (
    <>
      <Stage tone={star ? toneFor(star) : DEFAULT_TONE} className={styles.stage} underHeader aria-labelledby="group-title">
        <div className={`wrap ${styles.stageInner}`}>
          <Back />
          <Seats people={group.people} dish={star} />
          <div className={styles.words}>
            <div aria-live="polite">
              <h1 id="group-title">{status ? STATUS[status].headline : 'This group order is closed'}</h1>
              <p className={styles.lead}>
                {status ? STATUS[status].next : `Nothing was ordered. It was for ${group.restaurant_name}.`}
              </p>
            </div>
            {status && status !== 'CANCELLED' && <StatusSteps status={status} />}
            {group.order_id ? (
              <LinkButton variant="stage" large to={orderPath(group.order_id)}>
                Track the order
              </LinkButton>
            ) : (
              !status && (
                <LinkButton variant="stage" large to={PATHS.home}>
                  Find food
                </LinkButton>
              )
            )}
          </div>
        </div>
      </Stage>
      {status && (
        <div className={`wrap ${layout.page}`}>
          <Backdrop />
          <section className={styles.shares} aria-labelledby="shares">
            <h2 id="shares">Who had what</h2>
            {status !== 'CANCELLED' && !group.is_host && me && (
              <p>
                You owe {host} <strong>{rupees(me.share)}</strong>.
              </p>
            )}
            <People group={group} />
            <p className={styles.sum}>
              <span>Total</span>
              <span>{rupees(group.total)}</span>
            </p>
          </section>
        </div>
      )}
    </>
  );
}

const Back = () => (
  <LinkButton to={PATHS.home} variant="quiet" className={layout.back} icon={<ArrowLeft aria-hidden size={20} />}>
    All kitchens
  </LinkButton>
);
