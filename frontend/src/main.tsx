import '@fontsource-variable/mona-sans/wdth.css';
import './styles/tokens.css';
import './styles/base.css';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app/App';

// After a new release, a tab that is still open asks for files that are gone. A reload fetches the new ones,
// at most once a minute, so a file that is really missing cannot cause a loop.
window.addEventListener('vite:preloadError', () => {
  const key = 'twiggy-reloaded-at';
  if (Date.now() - Number(sessionStorage.getItem(key)) < 60_000) return;
  sessionStorage.setItem(key, String(Date.now()));
  window.location.reload();
});

createRoot(document.getElementById('root') as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
