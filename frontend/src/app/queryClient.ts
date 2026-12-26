import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query';
import { ApiError } from '../api/http';

/** A session that ended anywhere in the app sends the visitor back to the welcome screen. */
function onError(error: unknown) {
  if (error instanceof ApiError && error.code === 'UNAUTHENTICATED') {
    queryClient.setQueryData(['me'], null);
  }
}

/** Asking again would get the same answer, or would only add to the load of a server that is too slow. */
const isFinal = (error: Error) =>
  error instanceof ApiError && (error.code === 'SLOW' || (error.status >= 400 && error.status < 500));

export const queryClient: QueryClient = new QueryClient({
  queryCache: new QueryCache({ onError }),
  mutationCache: new MutationCache({ onError }),
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: (failures, error) => failures < 1 && !isFinal(error),
      // Spread out, so a server that is recovering does not meet everyone again in the same second.
      retryDelay: () => 1000 + Math.random() * 2000,
    },
  },
});
