import Link from "next/link";

import { logout } from "@/lib/actions";
import type { User } from "@/lib/types";

import { NavLinks } from "./NavLinks";

const ROLE_NAMES = { customer: "Customer", employee: "Employee", admin: "Admin" } as const;

export function DemoNotice() {
  return <span className="notice">Simulated bank with an AI assistant</span>;
}

export function BeakLine() {
  return <div className="beakline" aria-hidden="true"><span /><span /><span /></div>;
}

// `plain` leaves the beak line off, for the landing page where the black hero follows directly.
export function TopBar({ user, plain = false, links: pageLinks = [] }: { user?: User; plain?: boolean; links?: { href: string; label: string }[] }) {
  const links = !user ? pageLinks : {
    customer: [{ href: "/accounts", label: "Accounts and transfers" }, { href: "/invest", label: "Invest" }, { href: "/ask", label: "Policy questions" }],
    employee: [{ href: "/staff/fraud", label: "Fraud review" }, { href: "/staff/approvals", label: "Approvals" }, { href: "/ask", label: "Policy questions" }],
    admin: [{ href: "/staff/audit", label: "Oversight" }, { href: "/staff/model", label: "Fraud model" }, { href: "/ask", label: "Policy questions" }],
  }[user.role];
  return (
    <header className="bar">
      <div className="bar__inner">
        <Link href="/" className="wordmark"><span className="beakline" aria-hidden="true"><span /><span /><span /></span>PuffinBank</Link>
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
      {!plain && <BeakLine />}
    </header>
  );
}
