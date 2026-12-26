import { autumn } from './autumn';
import { chill } from './chill';
import { holiday } from './holiday';
import { newYear } from './newYear';
import { rainy } from './rainy';
import { spring } from './spring';
import { summer } from './summer';
import type { Season, SeasonId } from './types';
import { winter } from './winter';

export const SEASONS: Season[] = [holiday, newYear, winter, spring, summer, rainy, autumn, chill];

export function containsDay(season: Season, monthDay: string): boolean {
  const { start, end } = season;
  return start <= end
    ? monthDay >= start && monthDay <= end
    : monthDay >= start || monthDay <= end;
}

export function seasonForDay(monthDay: string): Season {
  const season = SEASONS.find((candidate) => containsDay(candidate, monthDay));
  if (!season) throw new Error(`No season covers ${monthDay}`);
  return season;
}

export const seasonById = (id: string | null): Season | undefined =>
  SEASONS.find((season) => season.id === (id as SeasonId));

export type { Season, SeasonId };
