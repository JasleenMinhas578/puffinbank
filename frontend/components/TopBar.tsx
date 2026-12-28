import Link from "next/link";

import { logout } from "@/lib/actions";
import type { User } from "@/lib/types";

import { NavLinks } from "./NavLinks";

const ROLE_NAMES = { customer: "Customer", employee: "Employee", admin: "Admin" } as const;

export function DemoNotice() {
  return <span className="notice">Fictional demo, synthetic data</span>;
}

export function TopBar({ user }: { user?: User }) {
  const links = !user ? [] : {
    customer: [{ href: "/accounts", label: "Accounts and transfers" }, { href: "/assistant", label: "Puffin assistant" }, { href: "/ask", label: "Policy questions" }],
    employee: [{ href: "/staff/fraud", label: "Fraud review" }, { href: "/staff/approvals", label: "Approvals" }, { href: "/ask", label: "Policy questions" }],
    admin: [{ href: "/staff/audit", label: "Audit log" }, { href: "/ask", label: "Policy questions" }],
  }[user.role];
  return (
    <header className="bar">
      <div className="bar__inner">
        <Link href="/" className="wordmark">PuffinBank</Link>
        {links.length > 0 && <NavLinks links={links} />}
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
