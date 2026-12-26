import { Button, LinkButton } from '../components/Button';
import { EmptyState } from '../components/States';

export function NotFound() {
  return (
    <EmptyState title="We can’t find that page">
      <p>The address may be old or mistyped.</p>
      <LinkButton to="/">Go to the home page</LinkButton>
    </EmptyState>
  );
}

export function RouteError() {
  return (
    <main>
      <EmptyState title="Something broke on this screen">
        <p>Your cart and orders are safe. Reload the page to carry on.</p>
        <Button onClick={() => window.location.reload()}>Reload the page</Button>
      </EmptyState>
    </main>
  );
}
