"use client";

import { useActionState } from "react";
import { CircleAlert } from "lucide-react";

import { login, type LoginState } from "@/lib/actions";

export function LoginForm() {
  // useActionState runs the server action and gives back its result and a "pending" flag.
  const [state, action, pending] = useActionState<LoginState, FormData>(login, {});
  return (
    <form action={action} className="panel" noValidate>
      <h2>Log in</h2>
      <div className="field">
        <label htmlFor="email">Email</label>
        <input id="email" name="email" type="email" className="input" autoComplete="username" defaultValue={state.email} required />
      </div>
      <div className="field">
        <label htmlFor="password">Password</label>
        <input id="password" name="password" type="password" className="input" autoComplete="current-password" required />
      </div>
      {state.error && (
        <p className="message message--error" role="alert">
          <CircleAlert size={16} aria-hidden="true" />
          {state.error}
        </p>
      )}
      <button type="submit" className="button button--primary button--full" disabled={pending}>
        {pending ? "Logging in…" : "Log in"}
      </button>
    </form>
  );
}
