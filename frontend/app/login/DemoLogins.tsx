"use client";

import { useActionState } from "react";

import { login, type LoginState } from "@/lib/actions";
import { DEMO_LOGINS, DEMO_PASSWORD, DEMO_PIN } from "@/lib/demo";

export function DemoLogins() {
  const [state, action, pending] = useActionState<LoginState, FormData>(login, {});
  return (
    <div>
      <h2>Demo logins</h2>
      <p className="muted" style={{ margin: "var(--space-2) 0 var(--space-3)" }}>
        Each role sees different pages. These accounts are demo-only and share the
        password <span className="mono">{DEMO_PASSWORD}</span>. Customers also have the
        PIN <span className="mono">{DEMO_PIN}</span> for the support chat on the home page.
      </p>
      <div className="tablewrap">
        <table className="table">
          <thead>
            <tr><th scope="col">Role</th><th scope="col">Name</th><th scope="col" className="hide-narrow">Email</th><th scope="col"><span className="visually-hidden">Log in</span></th></tr>
          </thead>
          <tbody>
            {DEMO_LOGINS.map((demo) => (
              <tr key={demo.email}>
                <td>{demo.role}</td>
                <td className="nowrap">{demo.name}</td>
                <td className="mono hide-narrow">{demo.email}</td>
                <td className="num">
                  <form action={action}>
                    <input type="hidden" name="email" value={demo.email} />
                    <input type="hidden" name="password" value={DEMO_PASSWORD} />
                    <button type="submit" className="button button--quiet button--small demo__login" disabled={pending}>
                      Log in as {demo.name.split(" ")[0]}
                    </button>
                  </form>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {state.error && <p className="message message--error" role="alert">{state.error}</p>}
    </div>
  );
}
