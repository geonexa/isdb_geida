import { Info } from "lucide-react";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";

/** An "i" button that opens a short explanation. The box is as wide as the nearest positioned parent (its line). */
export function InfoTip({ label, children }: { label: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const id = useId();

  useEffect(() => {
    if (!open) return;
    const outside = (e: PointerEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") { setOpen(false); button.current?.focus(); } };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("pointerdown", outside); document.removeEventListener("keydown", onKey); };
  }, [open]);

  return (
    <span className="info-tip" ref={ref}>
      <button type="button" ref={button} className="info-tip-btn" aria-label={label} aria-expanded={open} aria-controls={open ? id : undefined}
        onClick={() => setOpen((v) => !v)}><Info aria-hidden="true" /></button>
      {open && <span className="info-tip-box" id={id} role="status">{children}</span>}
    </span>
  );
}
