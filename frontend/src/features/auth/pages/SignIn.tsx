import { useEffect, useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";

import { ApiError, api } from "@/shared/api/client";
import type { User, VerifyState } from "@/shared/api/types";
import { useAuth } from "@/features/auth/AuthContext";
import { Field, FormAlert } from "@/shared/components/Field";
import { SubmitButton } from "@/shared/components/SubmitButton";
import { useToast } from "@/shared/components/Toasts";
import { useBusy } from "@/shared/lib/busy";
import { useTitle } from "@/shared/lib/dom";

/** Only same-site paths are allowed as ?next= targets (browsers read "/\\site.com" as another site too). */
export function safeNext(next: string | null) {
  if (!next || !next.startsWith("/")) return "/";
  try {
    const url = new URL(next, location.origin);
    const path = url.pathname + url.search + url.hash;
    return url.origin === location.origin && !path.startsWith("//") ? path : "/";
  } catch {
    return "/";
  }
}

export default function SignIn() {
  useTitle("Sign in");
  const { user, setUser } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = safeNext(params.get("next"));
  const email = (useLocation().state as { email?: string } | null)?.email ?? "";   // from the register page
  const [form, setForm] = useState({ username: email, password: "", remember: true });
  const [err, setErr] = useState<string | null>(null);
  const { busy, begin, end } = useBusy();

  useEffect(() => { if (user) navigate(next, { replace: true }); }, [user, next, navigate]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!begin()) return;
    setErr(null);
    try {
      const r = await api<{ user: User }>("/api/auth/sign-in/", { method: "POST", body: form });
      toast("You're signed in.", "success", "bottom");
      setUser(r.user);
    } catch (ex) {
      if (ex instanceof ApiError && ex.status === 403 && ex.data.verify) {
        toast("Verify your email to finish setting up your account.", "info");
        navigate("/accounts/verify", { state: { verify: ex.data.verify as VerifyState, next } });
        return;
      }
      setErr(ex instanceof Error ? ex.message : String(ex));
    } finally {
      end();
    }
  }

  return (
    <>
      <h1>Sign in</h1>
      <p className="auth-lead">Sign in to access GEIDA's geospatial resources and analytical capabilities.</p>
      <FormAlert text={err} />
      <form className="form" noValidate onSubmit={submit}>
        <Field label="Email or username" autoComplete="username" autoFocus={!email} placeholder="name@isdb.org"
          value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
        <Field label="Password" type="password" autoComplete="current-password" autoFocus={!!email}
          aside={<Link className="field-link" to="/accounts/password-reset">Forgot password?</Link>}
          value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <label className="check">
          <input type="checkbox" className="checkbox" checked={form.remember} onChange={(e) => setForm({ ...form, remember: e.target.checked })} />
          <span>Keep me signed in</span>
        </label>
        <SubmitButton busy={busy} label="Sign in" busyLabel="Signing in…" />
      </form>
      <p className="auth-switch">New to GEIDA? <Link to="/accounts/register">Create an account</Link></p>
    </>
  );
}
