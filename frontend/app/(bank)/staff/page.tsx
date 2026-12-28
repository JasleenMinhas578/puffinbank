import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { StatusLabel } from "@/components/StatusLabel";
import { requireUser } from "@/lib/session";

export const metadata: Metadata = { title: "Staff home" };

const WORK = {
  employee: [
    { name: "Fraud review queue", what: "Transfers held by the fraud check, with the risk score and reasons, to approve or reject.", href: "/staff/fraud" },
    { name: "Approval queue", what: "Actions the assistant has requested for a customer that need a person to decide.", href: null },
  ],
  admin: [
    { name: "Audit log", what: "Who did what, when, and whether it came through the assistant.", href: null },
  ],
} as const;

export default async function StaffPage() {
  const user = await requireUser();
  if (user.role === "customer") redirect("/accounts");
  const rows = WORK[user.role];
  return (
    <>
      <h1>{user.role === "admin" ? "Admin" : "Employee"} home</h1>
      <p style={{ margin: "var(--space-3) 0 var(--space-4)" }}>
        You are logged in as {user.full_name}. These are the pages for your role.
      </p>
      <div className="tablewrap">
        <table className="table">
          <thead><tr><th scope="col">Page</th><th scope="col">What it shows</th><th scope="col">In this demo</th></tr></thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.name}>
                <td className="strong nowrap">{row.href ? <Link href={row.href}>{row.name}</Link> : row.name}</td>
                <td>{row.what}</td>
                <td><StatusLabel status={row.href ? "live" : "planned"} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
