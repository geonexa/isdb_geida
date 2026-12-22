import { LoaderCircle } from "lucide-react";

/** A form's main button: while the request runs it shows a spinner and `busyLabel`, and can't be clicked again. */
export function SubmitButton({ busy, label, busyLabel, disabled = false }: {
  busy: boolean; label: string; busyLabel: string; disabled?: boolean;
}) {
  return (
    <button className="btn btn-dark btn-block" type="submit" disabled={busy || disabled} aria-busy={busy}>
      {busy && <LoaderCircle className="btn-spin" aria-hidden="true" />}
      {busy ? busyLabel : label}
    </button>
  );
}
