import { createContext, type ReactNode, use, useLayoutEffect, useState } from 'react';
import { cssName } from './cssName';
import { monthDayInIndia } from './date';
import { seasonById, seasonForDay } from './index';
import type { Season, SeasonId } from './types';

const PREVIEW_KEY = 'twiggy-season-preview';

interface SeasonContextValue {
  season: Season;
  today: Season;
  preview: (id: SeasonId | null) => void;
}

const SeasonContext = createContext<SeasonContextValue | null>(null);

export function SeasonProvider({ children }: { children: ReactNode }) {
  const [chosen, setChosen] = useState(() => sessionStorage.getItem(PREVIEW_KEY));
  const today = seasonForDay(monthDayInIndia());
  const season = seasonById(chosen) ?? today;

  useLayoutEffect(() => {
    const root = document.documentElement;
    for (const [token, value] of Object.entries(season.colors)) {
      root.style.setProperty(cssName(token), value);
    }
    root.dataset.season = season.id;
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', season.colors.bg);
  }, [season]);

  const preview = (id: SeasonId | null) => {
    if (id) sessionStorage.setItem(PREVIEW_KEY, id);
    else sessionStorage.removeItem(PREVIEW_KEY);
    setChosen(id);
  };

  return <SeasonContext value={{ season, today, preview }}>{children}</SeasonContext>;
}

export function useSeason() {
  const value = use(SeasonContext);
  if (!value) throw new Error('useSeason needs <SeasonProvider>');
  return value;
}
