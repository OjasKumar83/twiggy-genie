import { Sparkle } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router';
import { Button } from '../../components/Button';
import { PATHS } from '../../lib/paths';
import { useSeason } from '../../seasons/SeasonProvider';
import { SeasonScene } from '../../seasons/scenes/SeasonScene';
import styles from './Hero.module.css';

/** The one main action of the app: say what you feel like eating. */
export function Hero({ name }: { name: string }) {
  const { season } = useSeason();
  const navigate = useNavigate();
  const [wish, setWish] = useState('');

  const ask = (message: string) =>
    void navigate(PATHS.genie, { state: message.trim() ? { message: message.trim() } : null });

  return (
    <section className={styles.hero} aria-labelledby="hero-title">
      <SeasonScene className={styles.scene} />
      <div className={styles.copy}>
        <p className={styles.greeting} data-enter>
          {season.greeting}, {name}
        </p>
        <h1 id="hero-title" data-enter>
          What do you feel like eating?
        </h1>
        <p className={styles.tagline} data-enter>
          {season.tagline}
        </p>
        <form
          className={styles.form}
          data-enter
          onSubmit={(event) => {
            event.preventDefault();
            ask(wish);
          }}
        >
          <label htmlFor="wish" className="visually-hidden">
            Tell Genie what you feel like eating
          </label>
          <input
            id="wish"
            value={wish}
            maxLength={500}
            autoComplete="off"
            placeholder="Like “spicy veg under ₹300”"
            onChange={(event) => setWish(event.target.value)}
          />
          <Button type="submit" variant="hero" large icon={<Sparkle aria-hidden size={24} />}>
            Ask Genie
          </Button>
        </form>
        <p className={styles.note} data-enter>
          Genie finds it, fills your cart and waits for your yes.
        </p>
      </div>
    </section>
  );
}
