import { BadgePercent, Star, Timer } from 'lucide-react';
import { RollingNumber } from '../../components/RollingNumber';
import type { Filters } from './filters';
import styles from './Restaurants.module.css';

interface Props {
  filters: Filters;
  onChange: (changes: Partial<Filters>) => void;
  cuisines: string[];
  range: [number, number] | null;
}

export function RestaurantFilters({ filters, onChange, cuisines, range }: Props) {
  const within = filters.within ?? range?.[1] ?? 0;
  return (
    <div className={styles.filters}>
      {range && (
        <div className={styles.dial}>
          <label htmlFor="within">
            <Timer aria-hidden size={20} />
            {filters.within === null ? (
              'I can wait as long as it takes'
            ) : (
              <>
                Food within&nbsp;
                <b>
                  <RollingNumber value={within} />
                </b>
                &nbsp;min
              </>
            )}
          </label>
          <input
            id="within"
            type="range"
            min={range[0]}
            max={range[1]}
            step={5}
            value={within}
            aria-valuetext={filters.within === null ? 'Any time' : `Within ${within} minutes`}
            style={{ '--fill': `${((within - range[0]) / (range[1] - range[0])) * 100}%` } as React.CSSProperties}
            onChange={(event) => {
              const minutes = Number(event.target.value);
              // The far end is "any time", so nothing is hidden by accident.
              onChange({ within: minutes >= range[1] ? null : minutes });
            }}
          />
        </div>
      )}
      <div className={styles.chips} role="group" aria-label="Filter restaurants">
        <Chip on={filters.offersOnly} onClick={() => onChange({ offersOnly: !filters.offersOnly })}>
          <BadgePercent aria-hidden size={18} /> Offers
        </Chip>
        <Chip on={filters.topRated} onClick={() => onChange({ topRated: !filters.topRated })}>
          <Star aria-hidden size={18} /> Rated 4+
        </Chip>
        {cuisines.map((cuisine) => (
          <Chip
            key={cuisine}
            on={filters.cuisine === cuisine}
            onClick={() => onChange({ cuisine: filters.cuisine === cuisine ? null : cuisine })}
          >
            {cuisine}
          </Chip>
        ))}
      </div>
    </div>
  );
}

function Chip({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" className={styles.chip} aria-pressed={on} onClick={onClick}>
      {children}
    </button>
  );
}
