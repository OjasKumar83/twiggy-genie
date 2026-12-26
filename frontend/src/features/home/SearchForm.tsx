import { Search } from 'lucide-react';
import { type FormEvent, useId, useState } from 'react';
import { useNavigate } from 'react-router';
import { Button } from '../../components/Button';
import { searchPath } from '../../lib/paths';
import styles from './Restaurants.module.css';

export function SearchForm({ initial = '' }: { initial?: string }) {
  const [query, setQuery] = useState(initial);
  const navigate = useNavigate();
  const id = useId();

  function submit(event: FormEvent) {
    event.preventDefault();
    if (query.trim()) void navigate(searchPath(query.trim()));
  }

  return (
    <form role="search" className={styles.search} onSubmit={submit}>
      <label htmlFor={id}>Search for a dish</label>
      <input id={id} type="search" maxLength={200} placeholder="Like dosa or biryani" value={query} onChange={(event) => setQuery(event.target.value)} />
      <Button type="submit" variant="secondary" icon={<Search aria-hidden size={22} />}>
        Search
      </Button>
    </form>
  );
}
