import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, ArrowRight, Info, Search } from 'lucide-react';
import { useSearchParams } from 'react-router';
import { searchRestaurants } from '../../api/restaurants';
import { Button, LinkButton } from '../../components/Button';
import { DishCard } from '../../components/DishCard';
import { Rating } from '../../components/Facts';
import { Sprig } from '../../components/Sprig';
import { EmptyState, ErrorState, Loading, Notice } from '../../components/States';
import { baseDishName } from '../../lib/dishImage';
import { plural } from '../../lib/format';
import { friendlyNotes } from '../../lib/messages';
import { PATHS, restaurantPath } from '../../lib/paths';
import { useDocumentTitle } from '../../lib/useDocumentTitle';
import { useAsk } from '../ask/AskProvider';
import { useUser } from '../auth/useSession';
import { OfferRibbon } from '../offers/OfferRibbon';
import { useOffers } from '../offers/useOffers';
import { asSaved } from '../saved/HeartButton';
import styles from './Restaurants.module.css';

export function SearchPage() {
  const [params] = useSearchParams();
  const query = params.get('q')?.trim() ?? '';
  const { city } = useUser();
  useDocumentTitle(query ? `Search: ${query}` : 'Search');
  const offers = useOffers();
  const ask = useAsk();
  const search = useQuery({
    queryKey: ['search', city, query, 'page'],
    queryFn: ({ signal }) => searchRestaurants({ query, limit: 20 }, signal),
    enabled: query !== '',
  });

  return (
    <div className={styles.page}>
      <div>
        <LinkButton to={PATHS.home} variant="quiet" icon={<ArrowLeft aria-hidden size={22} />}>
          Home
        </LinkButton>
      </div>
      <div className={styles.head}>
        <h1>{query ? `Places for “${query}”` : 'Search'}</h1>
        <Button variant="secondary" onClick={ask} icon={<Search aria-hidden size={20} />}>
          {query ? 'Search again' : 'Search'}
        </Button>
      </div>

      {!query ? (
        <EmptyState title="What are you looking for?">
          <p>Press Search and type a dish, like dosa.</p>
        </EmptyState>
      ) : search.isPending ? (
        <Loading label={`Looking for ${query} in ${city}…`} cards={3} />
      ) : search.isError ? (
        <ErrorState error={search.error} onRetry={() => void search.refetch()} />
      ) : (
        <>
          {friendlyNotes(search.data.note).map((note) => (
            <Notice key={note} icon={<Info aria-hidden size={22} />}>
              {note}
            </Notice>
          ))}
          {!search.data.restaurants.length ? (
            <EmptyState title={`Nothing in ${city} matches that`}>
              <p>Try a shorter name, or ask Genie to find something close.</p>
              <LinkButton to={PATHS.genie} state={{ message: query }} icon={<Sprig size={20} />}>
                Ask Genie
              </LinkButton>
            </EmptyState>
          ) : (
            <ul className={styles.results}>
              {search.data.restaurants.map((restaurant) => {
                const names = [...new Set(restaurant.matching_dishes.map((dish) => baseDishName(dish.name)))];
                const offer = offers?.get(restaurant.restaurant_id);
                const link = restaurantPath(restaurant.restaurant_id, names);
                return (
                  <li key={restaurant.restaurant_id} className={styles.result}>
                    <div className={styles.resultHead}>
                      <h2>{restaurant.name}</h2>
                      <Rating value={restaurant.rating} />
                    </div>
                    <p className={styles.soft}>
                      {restaurant.cuisine} · {plural(restaurant.total_matching_dishes, 'matching dish', 'matching dishes')}
                    </p>
                    {offer && <OfferRibbon offer={offer} />}
                    <ul className={styles.matches}>
                      {restaurant.matching_dishes.map((dish) => (
                        <DishCard key={dish.dish_id} dish={asSaved(dish, restaurant)} />
                      ))}
                    </ul>
                    <div>
                      <LinkButton to={link} variant="secondary">
                        Open menu <ArrowRight aria-hidden size={20} style={{ display: 'inline', verticalAlign: '-0.2em' }} />
                      </LinkButton>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
