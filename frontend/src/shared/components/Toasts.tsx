import { CircleAlert, CircleCheck, Info, X } from "lucide-react";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";

type Kind = "success" | "error" | "info";
type Place = "top" | "bottom";   // both on the right; "bottom" is for signed in / signed out
type Toast = { id: number; kind: Kind; text: string; place: Place };

const ToastContext = createContext<(text: string, kind?: Kind, place?: Place) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const seq = useRef(0);
  const dismiss = useCallback((id: number) => setToasts((t) => t.filter((x) => x.id !== id)), []);
  const push = useCallback((text: string, kind: Kind = "info", place: Place = "top") => {
    const id = ++seq.current;
    setToasts((t) => [...t, { id, kind, text, place }]);
    if (kind !== "error") setTimeout(() => dismiss(id), 6000);
  }, [dismiss]);
  // Plain-JS code (the Geo-Portal engine) shows toasts with
  // window.dispatchEvent(new CustomEvent("geida:toast", { detail: { text, kind } })).
  useEffect(() => {
    const on = (e: Event) => { const d = (e as CustomEvent<{ text: string; kind?: Kind }>).detail; if (d?.text) push(d.text, d.kind ?? "info"); };
    window.addEventListener("geida:toast", on);
    return () => window.removeEventListener("geida:toast", on);
  }, [push]);
  const Icon = { success: CircleCheck, error: CircleAlert, info: Info };
  return (
    <ToastContext.Provider value={push}>
      {children}
      {(["top", "bottom"] as const).map((place) => toasts.some((t) => t.place === place) && (
        <div key={place} className={`toasts toasts-${place}`} role="status" aria-live="polite">
          {toasts.filter((t) => t.place === place).map((t) => {
            const I = Icon[t.kind];
            return (
              <div key={t.id} className={`toast toast-${t.kind}`}>
                <I aria-hidden="true" />
                <span>{t.text}</span>
                <button type="button" className="toast-close" aria-label="Dismiss" onClick={() => dismiss(t.id)}>
                  <X aria-hidden="true" />
                </button>
              </div>
            );
          })}
        </div>
      ))}
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);
