import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router';
import { getMe, logout } from '../../api/auth';
import { ApiError } from '../../api/http';
import type { User } from '../../api/types';

const meKey = ['me'] as const;

/** `null` means signed out. */
export const useMe = () =>
  useQuery({
    queryKey: meKey,
    staleTime: Infinity,
    queryFn: () =>
      getMe().catch((error: unknown) => {
        if (error instanceof ApiError && error.code === 'UNAUTHENTICATED') return null;
        throw error;
      }),
  });

/** The signed-in user. Only for screens behind <RequireUser>. */
export function useUser(): User {
  const { data } = useMe();
  if (!data) throw new Error('useUser needs a signed-in user');
  return data;
}

export function useSignIn() {
  const queryClient = useQueryClient();
  return (user: User) => {
    queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== 'me' });
    queryClient.setQueryData(meKey, user);
  };
}

export function useSignOut() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  return useMutation({
    mutationFn: logout,
    onSuccess: async () => {
      sessionStorage.removeItem('twiggy-mock-chat');
      sessionStorage.removeItem('twiggy-mock-chat-bill');
      await navigate('/welcome', { replace: true });
      queryClient.clear();
    },
  });
}
