import { ArrowRight, LogIn } from 'lucide-react';
import { LinkButton } from '../../components/Button';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import styles from './Auth.module.css';
import { AuthLayout } from './AuthLayout';
import { useReturnTo } from './returnTo';

export function WelcomePage() {
  useDocumentTitle('Welcome');
  const { state, invited } = useReturnTo();
  return (
    <AuthLayout>
      <div className={styles.form}>
        <h1>{invited ? 'Your friends saved you a seat.' : 'Good food, without the guesswork.'}</h1>
        <p className={styles.lead}>
          {invited
            ? 'You have a link to a group order. Sign in or make an account, then pick your own dishes.'
            : 'Tell Genie what you feel like eating. You see the full bill and say yes before anything is ordered.'}
        </p>
        <LinkButton to={PATHS.signup} state={state} wide large icon={<ArrowRight aria-hidden size={24} />}>
          Create my account
        </LinkButton>
        <LinkButton to={PATHS.login} state={state} variant="secondary" wide large icon={<LogIn aria-hidden size={24} />}>
          I already have an account
        </LinkButton>
      </div>
    </AuthLayout>
  );
}
