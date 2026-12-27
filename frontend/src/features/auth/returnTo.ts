import { matchPath, useLocation } from 'react-router';
import { PATHS } from '../../lib/paths';

/** Carried from page to page while signing in, so people arrive where they were going, such as a shared link. */
export interface ReturnState {
  from?: string;
}

export function useReturnTo() {
  const state = (useLocation().state ?? {}) as ReturnState;
  const from = state.from ?? PATHS.home;
  return { state, from, invited: matchPath(PATHS.group, from) !== null };
}
