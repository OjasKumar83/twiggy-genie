import { useMutation } from '@tanstack/react-query';
import { ArrowLeft } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router';
import { signup } from '../../api/auth';
import { ApiError } from '../../api/http';
import { Button } from '../../components/Button';
import { Notice } from '../../components/States';
import { friendlyError } from '../../lib/messages';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { joinAllergens } from './AllergyPicker';
import styles from './Auth.module.css';
import { AuthLayout } from './AuthLayout';
import { emptyDraft, type SignupDraft, type StepProps, STEPS } from './signupSteps';
import { useReturnTo } from './returnTo';
import { useSignIn } from './useSession';

export function SignupPage() {
  useDocumentTitle('Create account');
  const signIn = useSignIn();
  const { state } = useReturnTo();
  const navigate = useNavigate();
  const [index, setIndex] = useState(0);
  const [draft, setDraft] = useState<SignupDraft>(emptyDraft);
  const [errors, setErrors] = useState<StepProps['errors']>({});
  const step = STEPS[index] ?? STEPS[0]!;
  const last = index === STEPS.length - 1;

  const create = useMutation({
    mutationFn: () =>
      signup({
        name: draft.name.trim(),
        email: draft.email.trim(),
        password: draft.password,
        city: draft.city,
        diet: draft.diet || 'nonveg',
        allergens: joinAllergens(draft.picked, draft.other),
        address: draft.address.trim() || null,
        budget: draft.budget ? Number(draft.budget) : null,
      }),
    onSuccess: signIn,
    onError: (error) => {
      // The only problem an earlier step can cause: go back to it.
      if (error instanceof ApiError && error.code === 'EMAIL_TAKEN') {
        setIndex(1);
        setErrors({ email: friendlyError(error) });
      }
    },
  });

  function next() {
    const found = step.check(draft);
    setErrors(found);
    if (Object.keys(found).length) return;
    if (last) create.mutate();
    else setIndex(index + 1);
  }

  function back() {
    setErrors({});
    create.reset();
    if (index === 0) void navigate(PATHS.welcome, { state });
    else setIndex(index - 1);
  }

  const nothingTicked = step.id === 'allergies' && !draft.picked.length && !draft.other.trim();
  const skipping = step.id === 'address' && !draft.address.trim();

  return (
    <AuthLayout compact>
      <form
        className={styles.form}
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          next();
        }}
      >
        <div className={styles.row}>
          <Button variant="quiet" onClick={back} icon={<ArrowLeft aria-hidden size={22} />}>
            Back
          </Button>
          <p role="status">
            Step {index + 1} of {STEPS.length}
          </p>
        </div>
        <div className={styles.progress} aria-hidden>
          <span style={{ width: `${((index + 1) / STEPS.length) * 100}%` }} />
        </div>
        <h1>{step.question}</h1>
        {step.why && <p className={styles.lead}>{step.why}</p>}
        {/* Keyed so that autofocus and field ids start fresh on each step. */}
        <div key={step.id} className={styles.form}>
          <step.Fields draft={draft} errors={errors} set={(changes) => setDraft((old) => ({ ...old, ...changes }))} />
        </div>
        {create.isError && <Notice tone="error">{friendlyError(create.error)}</Notice>}
        <Button type="submit" wide large busy={create.isPending}>
          {last ? 'Create my account' : nothingTicked ? 'No allergies, continue' : skipping ? 'Skip for now' : 'Continue'}
        </Button>
      </form>
    </AuthLayout>
  );
}
