import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { ArrowRight } from "lucide-react";

import { PageHead } from "@/components/PageHead";
import { api } from "@/lib/api";
import { requireUser } from "@/lib/session";
import type { AdminSummary, Approval, FraudAlert, ModelOverview } from "@/lib/types";

export const metadata: Metadata = { title: "Staff home" };

type Door = { href: string; name: string; what: string; count: string; waiting?: boolean };
type Tile = { label: string; value: string };

const waitingText = (n: number) => (n === 0 ? "Nothing waiting" : `${n} waiting`);

async function employeeHome(): Promise<{ tiles: Tile[]; doors: Door[] }> {
  const [alerts, approvals] = await Promise.all([
    api<FraudAlert[]>("/fraud/alerts?status=open"),
    api<Approval[]>("/approvals?status=pending"),
  ]);
  const highest = alerts.reduce((top, alert) => Math.max(top, Number(alert.score)), 0);
  return {
    tiles: [
      { label: "Held transfers waiting", value: String(alerts.length) },
      { label: "Unfreeze requests waiting", value: String(approvals.length) },
      { label: "Highest risk score waiting", value: alerts.length ? highest.toFixed(2) : "None" },
    ],
    doors: [
      { href: "/staff/fraud", name: "Fraud review", what: "Transfers the fraud check held, with the score and reasons. Approve or reject each one.", count: waitingText(alerts.length), waiting: alerts.length > 0 },
      { href: "/staff/approvals", name: "Approvals", what: "Requests to unfreeze a card. Only a person can approve them.", count: waitingText(approvals.length), waiting: approvals.length > 0 },
      { href: "/ask", name: "Policy questions", what: "Ask the policy documents, with the source named in every answer.", count: "11 documents" },
    ],
  };
}

async function adminHome(): Promise<{ tiles: Tile[]; doors: Door[] }> {
  const [summary, model] = await Promise.all([api<AdminSummary>("/admin/summary"), api<ModelOverview>("/admin/model")]);
  const flags = Object.values(summary.flags).reduce((sum, n) => sum + n, 0);
  const waiting = summary.waiting.held_transfers + summary.waiting.unfreeze_requests;
  const failed = summary.models.reduce((sum, row) => sum + row.failed, 0);
  const drifted = model.drift.filter((row) => row.status === "drifted").length;
  const scorer = model.active_version ? `Model v${model.active_version}` : "Rules";
  return {
    tiles: [
      { label: "Red flags, last 30 days", value: flags.toLocaleString("en-US") },
      { label: "Waiting for an employee", value: String(waiting) },
      { label: "Scoring live transfers", value: scorer },
      { label: "Failed model calls", value: String(failed) },
    ],
    doors: [
      { href: "/staff/audit", name: "Oversight", what: "What is waiting, the red flags, model failures, and the full audit log with filters.", count: `${flags.toLocaleString("en-US")} red flags`, waiting: flags > 0 },
      { href: "/staff/model", name: "Fraud model", what: "Train a version, compare it with the rules, watch for drift, and choose what scores live transfers.", count: drifted ? `${drifted} drifted` : "No drift", waiting: drifted > 0 },
      { href: "/ask", name: "Policy questions", what: "Ask the policy documents, with the source named in every answer.", count: "11 documents" },
    ],
  };
}

export default async function StaffPage() {
  const user = await requireUser();
  if (user.role === "customer") redirect("/accounts");
  const { tiles, doors } = user.role === "admin" ? await adminHome() : await employeeHome();
  return (
    <>
      <PageHead title={`Hello, ${user.full_name.split(" ")[0]}.`}>
        {user.role === "admin" ? "Admin view: what happened, what is waiting, and how the fraud model is doing." : "Employee view: the decisions that are waiting for a person."}
      </PageHead>
      <dl className={tiles.length === 3 ? "tiles tiles--three" : "tiles"}>
        {tiles.map((tile) => <div key={tile.label}><dt>{tile.label}</dt><dd>{tile.value}</dd></div>)}
      </dl>
      <h2 className="caption">Where to go</h2>
      <ul className="doors">
        {doors.map((door) => (
          <li key={door.href}>
            <Link href={door.href}>
              <strong>{door.name}</strong>
              <p>{door.what}</p>
              <span className="doors__count" data-waiting={door.waiting ? "true" : undefined}>{door.count}</span>
              <ArrowRight size={18} aria-hidden="true" />
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
