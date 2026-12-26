import { CircleCheck, TriangleAlert } from 'lucide-react';
import { createContext, type ReactNode, use, useCallback, useRef, useState } from 'react';
import styles from './Toast.module.css';

type Tone = 'success' | 'error';
type ShowToast = (message: string, tone?: Tone) => void;

const ToastContext = createContext<ShowToast>(() => undefined);

export const useToast = () => use(ToastContext);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<{ message: string; tone: Tone; key: number } | null>(null);
  const timer = useRef<number>(undefined);

  const show = useCallback<ShowToast>((message, tone = 'success') => {
    window.clearTimeout(timer.current);
    setToast({ message, tone, key: Date.now() });
    timer.current = window.setTimeout(() => setToast(null), tone === 'error' ? 8000 : 3500);
  }, []);

  return (
    <ToastContext value={show}>
      {children}
      <div className={styles.region} role="status" aria-live="polite">
        {toast && (
          <div key={toast.key} className={styles.toast} data-tone={toast.tone}>
            {toast.tone === 'success' ? <CircleCheck aria-hidden size={24} /> : <TriangleAlert aria-hidden size={24} />}
            <p>{toast.message}</p>
          </div>
        )}
      </div>
    </ToastContext>
  );
}
