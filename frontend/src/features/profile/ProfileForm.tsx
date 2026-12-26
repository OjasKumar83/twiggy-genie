import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { updateMe } from '../../api/auth';
import type { User } from '../../api/types';
import { Button } from '../../components/Button';
import { ChoiceCard, ChoiceGrid } from '../../components/ChoiceCard';
import { Field } from '../../components/Field';
import { Notice } from '../../components/States';
import { useToast } from '../../components/Toast';
import { CITIES, DIETS } from '../../lib/labels';
import { friendlyError } from '../../lib/messages';
import { AllergyPicker, joinAllergens, splitAllergens } from '../auth/AllergyPicker';
import styles from './Profile.module.css';

const draftFrom = (user: User) => ({
  name: user.name,
  diet: user.diet,
  city: user.city,
  address: user.address,
  budget: user.budget === null ? '' : String(user.budget),
  ...splitAllergens(user.allergens),
});

export function ProfileForm({ user }: { user: User }) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const [draft, setDraft] = useState(() => draftFrom(user));
  const set = (changes: Partial<typeof draft>) => setDraft((old) => ({ ...old, ...changes }));
  const budgetError = draft.budget && !/^\d{1,6}$/.test(draft.budget) ? 'Use whole rupees, for example 400.' : null;
  const moved = draft.city !== user.city;

  const save = useMutation({
    mutationFn: () =>
      updateMe({
        name: draft.name.trim(),
        diet: draft.diet,
        allergens: joinAllergens(draft.picked, draft.other),
        city: draft.city,
        // Left out when empty: the server then keeps the old address, or uses the new city's centre.
        ...(draft.address.trim() ? { address: draft.address.trim() } : {}),
        budget: draft.budget ? Number(draft.budget) : null,
      }),
    onSuccess: (updated) => {
      queryClient.setQueryData(['me'], updated);
      // Menus, search results and the bill all depend on the profile.
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== 'me' });
      setDraft(draftFrom(updated));
      toast('Your changes are saved');
    },
  });

  return (
    <form
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault();
        if (!budgetError) save.mutate();
      }}
    >
      <section className={styles.card}>
        <h2>About you</h2>
        <Field label="Your name">
          {(props) => <input {...props} required maxLength={120} autoComplete="name" value={draft.name} onChange={(e) => set({ name: e.target.value })} />}
        </Field>
        <p>
          <strong>Email</strong>
          <br />
          {user.email ?? 'Not set'} <span className={styles.soft}>(can’t be changed)</span>
        </p>
      </section>

      <section className={styles.card}>
        <h2>What you eat</h2>
        <ChoiceGrid legend="Your diet">
          {DIETS.map(({ value, label, hint }) => (
            <ChoiceCard key={value} type="radio" name="diet" value={value} label={label} hint={hint} checked={draft.diet === value} onChange={() => set({ diet: value })} />
          ))}
        </ChoiceGrid>
        <AllergyPicker picked={draft.picked} other={draft.other} onChange={(picked, other) => set({ picked, other })} />
      </section>

      <section className={styles.card}>
        <h2>Delivery</h2>
        <Field label="City">
          {(props) => (
            <select
              {...props}
              value={draft.city}
              onChange={(e) => set({ city: e.target.value, address: e.target.value === user.city ? user.address : '' })}
            >
              {CITIES.map((city) => (
                <option key={city}>{city}</option>
              ))}
            </select>
          )}
        </Field>
        <Field label="Address" hint={moved ? 'Add your address in the new city, or we will use the city centre.' : undefined}>
          {(props) => <textarea {...props} rows={3} maxLength={300} autoComplete="street-address" value={draft.address} onChange={(e) => set({ address: e.target.value })} />}
        </Field>
        <Field label="Usual budget in rupees (optional)" hint="Above this, we ask you twice before ordering. Leave empty for no limit." error={budgetError}>
          {(props) => <input {...props} inputMode="numeric" value={draft.budget} onChange={(e) => set({ budget: e.target.value.trim() })} />}
        </Field>
      </section>

      {save.isError && <Notice tone="error">{friendlyError(save.error)}</Notice>}
      <Button type="submit" large busy={save.isPending}>
        Save changes
      </Button>
    </form>
  );
}
