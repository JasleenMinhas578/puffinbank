import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { PageHead } from "@/components/PageHead";
import { StatusLabel } from "@/components/StatusLabel";
import { requireUser } from "@/lib/session";

export const metadata: Metadata = { title: "Staff home" };

const WORK = {
  employee: [
    { name: "Fraud review queue", what: "Transfers held by the fraud check, with the risk score and reasons, to approve or reject.", href: "/staff/fraud" },
    { name: "Approval queue", what: "Actions the assistant has requested for a customer that need a person to decide.", href: "/staff/approvals" },
  ],
  admin: [
    { name: "Audit log", what: "Who did what, when, and whether it came through the assistant.", href: "/staff/audit" },
  ],
} as const;

export default async function StaffPage() {
  const user = await requireUser();
  if (user.role === "customer") redirect("/accounts");
  const rows = WORK[user.role];
  return (
    <>
      <PageHead title={`${user.role === "admin" ? "Admin" : "Employee"} home`}>
        You are logged in as {user.full_name}. These are the pages for your role.
      </PageHead>
      <div className="tablewrap">
        <table className="table">
          <thead><tr><th scope="col">Page</th><th scope="col">What it shows</th><th scope="col">In this demo</th></tr></thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.name}>
                <td className="strong nowrap"><Link href={row.href}>{row.name}</Link></td>
                <td>{row.what}</td>
                <td><StatusLabel status="live" /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
