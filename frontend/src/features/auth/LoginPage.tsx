import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router';
import { login } from '../../api/auth';
import { Button } from '../../components/Button';
import { Field } from '../../components/Field';
import { Notice } from '../../components/States';
import { friendlyError } from '../../lib/messages';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import styles from './Auth.module.css';
import { AuthLayout } from './AuthLayout';
import { useReturnTo } from './returnTo';
import { useSignIn } from './useSession';

export function LoginPage() {
  useDocumentTitle('Sign in');
  const signIn = useSignIn();
  const { state } = useReturnTo();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const submit = useMutation({ mutationFn: () => login(email.trim(), password), onSuccess: signIn });

  return (
    <AuthLayout compact>
      <form
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault();
          submit.mutate();
        }}
      >
        <h1>Welcome back</h1>
        <Field label="Email">
          {(props) => (
            <input
              {...props}
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          )}
        </Field>
        <Field label="Password">
          {(props) => (
            <input
              {...props}
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          )}
        </Field>
        {submit.isError && <Notice tone="error">{friendlyError(submit.error)}</Notice>}
        <Button type="submit" wide large busy={submit.isPending}>
          Sign in
        </Button>
        <p className={styles.center}>
          New to Twiggy? <Link to={PATHS.signup} state={state}>Create an account</Link>
        </p>
      </form>
    </AuthLayout>
  );
}
