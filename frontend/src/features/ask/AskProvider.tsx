import { createContext, type ReactNode, use, useCallback, useEffect, useState } from 'react';
import { AskDialog } from './AskDialog';

const AskContext = createContext<() => void>(() => undefined);

/** Opens the one box for both asking Genie and searching menus. */
export const useAsk = () => use(AskContext);

export function AskProvider({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const ask = useCallback(() => setOpen(true), []);

  useEffect(() => {
    const shortcut = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k' && !document.querySelector('dialog[open]')) {
        event.preventDefault();
        setOpen(true);
      }
    };
    window.addEventListener('keydown', shortcut);
    return () => window.removeEventListener('keydown', shortcut);
  }, []);

  return (
    <AskContext value={ask}>
      {children}
      <AskDialog open={open} onClose={() => setOpen(false)} />
    </AskContext>
  );
}
