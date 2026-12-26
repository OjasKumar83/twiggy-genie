import { Navigate, Outlet } from 'react-router';
import { ErrorState, Loading } from '../components/States';
import { useMe } from '../features/auth/useSession';
import { PATHS } from '../lib/paths';

export function RequireUser() {
  const me = useMe();
  if (me.isPending) return <Splash />;
  if (me.isError) {
    return (
      <main>
        <ErrorState error={me.error} onRetry={() => void me.refetch()} />
      </main>
    );
  }
  return me.data ? <Outlet /> : <Navigate to={PATHS.welcome} replace />;
}

export function SignedOutOnly() {
  const me = useMe();
  if (me.isPending) return <Splash />;
  return me.data ? <Navigate to={PATHS.home} replace /> : <Outlet />;
}

export const Splash = () => (
  <main style={{ display: 'grid', placeItems: 'center', minHeight: '100dvh' }}>
    <Loading label="Opening Twiggy…" />
  </main>
);
