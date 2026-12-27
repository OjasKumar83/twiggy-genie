import { Navigate, Outlet, useLocation } from 'react-router';
import { ErrorState, Loading } from '../components/States';
import { type ReturnState, useReturnTo } from '../features/auth/returnTo';
import { useMe } from '../features/auth/useSession';
import { PATHS } from '../lib/paths';

export function RequireUser() {
  const me = useMe();
  const { pathname, search } = useLocation();
  if (me.isPending) return <Splash />;
  if (me.isError) {
    return (
      <main>
        <ErrorState error={me.error} onRetry={() => void me.refetch()} />
      </main>
    );
  }
  return me.data ? <Outlet /> : <Navigate to={PATHS.welcome} state={{ from: pathname + search } satisfies ReturnState} replace />;
}

export function SignedOutOnly() {
  const me = useMe();
  const { from } = useReturnTo();
  if (me.isPending) return <Splash />;
  return me.data ? <Navigate to={from} replace /> : <Outlet />;
}

export const Splash = () => (
  <main style={{ display: 'grid', placeItems: 'center', minHeight: '100dvh' }}>
    <Loading label="Opening Twiggy…" />
  </main>
);
