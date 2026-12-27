import { LogOut } from 'lucide-react';
import { Link } from 'react-router';
import { Button } from '../../components/Button';
import { Notice } from '../../components/States';
import { friendlyError } from '../../lib/messages';
import { PATHS } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useSignOut, useUser } from '../auth/useSession';
import { ConnectAi } from './ConnectAi';
import { LookPicker } from './LookPicker';
import styles from './Profile.module.css';
import { ProfileForm } from './ProfileForm';

export function ProfilePage() {
  useDocumentTitle('Your profile');
  const user = useUser();
  const signOut = useSignOut();

  return (
    <div className={styles.page}>
      <h1>Your profile</h1>
      <ProfileForm user={user} />
      <LookPicker />
      <ConnectAi />
      {signOut.isError && <Notice tone="error">{friendlyError(signOut.error)}</Notice>}
      <div>
        <Button variant="secondary" busy={signOut.isPending} onClick={() => signOut.mutate()} icon={<LogOut aria-hidden size={22} />}>
          Sign out
        </Button>
      </div>
      <Link to={PATHS.credits} className={styles.credits}>
        Photo credits
      </Link>
    </div>
  );
}
