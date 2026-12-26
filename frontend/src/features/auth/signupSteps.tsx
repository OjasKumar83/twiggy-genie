/** One question per step. Each step knows its own check and its own controls. */

import { Button } from '../../components/Button';
import { ChoiceCard, ChoiceGrid } from '../../components/ChoiceCard';
import { Field } from '../../components/Field';
import { VegMark } from '../../components/VegMark';
import type { Diet } from '../../api/types';
import { CITIES, DIETS } from '../../lib/labels';
import { AllergyPicker } from './AllergyPicker';
import styles from './Auth.module.css';

export interface SignupDraft {
  name: string;
  email: string;
  password: string;
  city: string;
  diet: Diet | '';
  picked: string[];
  other: string;
  address: string;
  budget: string;
}

export const emptyDraft: SignupDraft = {
  name: '',
  email: '',
  password: '',
  city: '',
  diet: '',
  picked: [],
  other: '',
  address: '',
  budget: '',
};

export interface StepProps {
  draft: SignupDraft;
  set: (changes: Partial<SignupDraft>) => void;
  errors: Partial<Record<keyof SignupDraft, string>>;
}

interface Step {
  id: string;
  question: string;
  why?: string;
  check: (draft: SignupDraft) => StepProps['errors'];
  Fields: (props: StepProps) => React.ReactNode;
}

export const STEPS: Step[] = [
  {
    id: 'name',
    question: 'What should we call you?',
    check: ({ name }) => (name.trim() ? {} : { name: 'Type your name to carry on.' }),
    Fields: ({ draft, set, errors }) => (
      <Field label="Your name" error={errors.name}>
        {(props) => (
          <input {...props} autoFocus autoComplete="name" maxLength={120} value={draft.name} onChange={(e) => set({ name: e.target.value })} />
        )}
      </Field>
    ),
  },
  {
    id: 'account',
    question: 'How will you sign in?',
    check: ({ email, password }) => ({
      ...(/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim()) ? {} : { email: 'Type an email like name@example.com.' }),
      ...(password.length >= 8 ? {} : { password: 'Use at least 8 letters or numbers.' }),
    }),
    Fields: ({ draft, set, errors }) => (
      <>
        <Field label="Email" error={errors.email}>
          {(props) => (
            <input {...props} autoFocus type="email" autoComplete="email" value={draft.email} onChange={(e) => set({ email: e.target.value })} />
          )}
        </Field>
        <Field label="Password" hint="At least 8 letters or numbers." error={errors.password}>
          {(props) => (
            <input {...props} type="password" autoComplete="new-password" maxLength={128} value={draft.password} onChange={(e) => set({ password: e.target.value })} />
          )}
        </Field>
      </>
    ),
  },
  {
    id: 'city',
    question: 'Which city are you in?',
    why: 'So we only show kitchens that can reach you.',
    check: ({ city }) => (city ? {} : { city: 'Tap your city to carry on.' }),
    Fields: ({ draft, set, errors }) => (
      <>
        <ChoiceGrid legend="Your city" hideLegend>
          {CITIES.map((city) => (
            <ChoiceCard key={city} type="radio" name="city" value={city} label={city} checked={draft.city === city} onChange={() => set({ city })} />
          ))}
        </ChoiceGrid>
        <StepError message={errors.city} />
      </>
    ),
  },
  {
    id: 'diet',
    question: 'What do you eat?',
    why: 'Dishes that don’t fit are hidden for you.',
    check: ({ diet }) => (diet ? {} : { diet: 'Tap one choice to carry on.' }),
    Fields: ({ draft, set, errors }) => (
      <>
        <ChoiceGrid legend="Your diet" hideLegend>
          {DIETS.map(({ value, label, hint }) => (
            <ChoiceCard key={value} type="radio" name="diet" value={value} label={label} hint={hint} checked={draft.diet === value} onChange={() => set({ diet: value })} />
          ))}
        </ChoiceGrid>
        <p>
          On menus you will see <VegMark type="veg" />, <VegMark type="egg" /> and <VegMark type="nonveg" />.
        </p>
        <StepError message={errors.diet} />
      </>
    ),
  },
  {
    id: 'allergies',
    question: 'Any food allergies?',
    why: 'Tick all that apply. We will not let these into your cart.',
    check: () => ({}),
    Fields: ({ draft, set }) => (
      <AllergyPicker hideLegend picked={draft.picked} other={draft.other} onChange={(picked, other) => set({ picked, other })} />
    ),
  },
  {
    id: 'address',
    question: 'Where should food come?',
    why: 'You can skip this for now. We will use the city centre until you add it.',
    check: () => ({}),
    Fields: ({ draft, set }) => (
      <Field label="Delivery address (optional)">
        {(props) => (
          <textarea {...props} rows={3} maxLength={300} autoComplete="street-address" placeholder="Flat, building, street, area" value={draft.address} onChange={(e) => set({ address: e.target.value })} />
        )}
      </Field>
    ),
  },
  {
    id: 'budget',
    question: 'What do you usually spend on an order?',
    why: 'Optional. If an order goes above this, we ask you twice.',
    check: ({ budget }) =>
      !budget || (/^\d+$/.test(budget) && Number(budget) <= 1_000_000) ? {} : { budget: 'Use whole rupees, for example 400.' },
    Fields: ({ draft, set, errors }) => (
      <Field label="Usual budget in rupees (optional)" error={errors.budget}>
        {(props) => (
          <>
            <input {...props} inputMode="numeric" value={draft.budget} placeholder="No limit" onChange={(e) => set({ budget: e.target.value.trim() })} />
            <div className={styles.quick}>
              {['200', '400', '600', '1000'].map((amount) => (
                <Button key={amount} variant={draft.budget === amount ? 'primary' : 'secondary'} aria-pressed={draft.budget === amount} onClick={() => set({ budget: amount })}>
                  ₹{amount}
                </Button>
              ))}
              <Button variant={draft.budget === '' ? 'primary' : 'secondary'} aria-pressed={draft.budget === ''} onClick={() => set({ budget: '' })}>
                No limit
              </Button>
            </div>
          </>
        )}
      </Field>
    ),
  },
];

const StepError = ({ message }: { message?: string }) =>
  message ? (
    <p role="alert" style={{ color: 'var(--danger)', fontWeight: 700 }}>
      {message}
    </p>
  ) : null;
