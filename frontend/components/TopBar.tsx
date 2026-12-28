import Link from "next/link";

import { logout } from "@/lib/actions";
import type { User } from "@/lib/types";

const ROLE_NAMES = { customer: "Customer", employee: "Employee", admin: "Admin" } as const;

export function DemoNotice() {
  return <span className="notice">Fictional demo, synthetic data</span>;
}

export function TopBar({ user, current }: { user?: User; current?: string }) {
  const links = !user ? [] : user.role === "customer"
    ? [{ href: "/accounts", label: "Accounts and transfers" }]
    : [{ href: "/staff", label: "Staff home" }];
  return (
    <header className="bar">
      <div className="bar__inner">
        <Link href="/" className="wordmark">PuffinBank</Link>
        {links.length > 0 && (
          <nav aria-label="Main">
            <ul className="nav">
              {links.map((link) => (
                <li key={link.href}>
                  <Link href={link.href} aria-current={current === link.href ? "page" : undefined}>{link.label}</Link>
                </li>
              ))}
            </ul>
          </nav>
        )}
        <div className="bar__end">
          <DemoNotice />
          {user ? (
            <>
              <span>{user.full_name} · {ROLE_NAMES[user.role]}</span>
              <form action={logout}><button type="submit" className="linkbutton">Log out</button></form>
            </>
          ) : (
            <Link href="/login">Log in</Link>
          )}
        </div>
      </div>
    </header>
  );
}
