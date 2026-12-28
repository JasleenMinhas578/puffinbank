import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Conversation } from "@/components/Conversation";
import { requireUser } from "@/lib/session";

export const metadata: Metadata = { title: "Puffin assistant" };

const CAN = [
  { what: "Check your balances", how: "Happens straight away" },
  { what: "List your transactions", how: "Happens straight away" },
  { what: "Answer policy questions", how: "From the bank's documents, with the source named" },
  { what: "Freeze a card", how: "Happens straight away" },
  { what: "Open a dispute on a transfer you sent", how: "Happens straight away" },
  { what: "Unfreeze a card", how: "Sends a request. An employee must approve it" },
  { what: "Send money", how: "Never. Use the Send money form" },
];

export default async function AssistantPage() {
  const user = await requireUser();
  if (user.role !== "customer") redirect("/staff");
  return (
    <div className="split">
      <div>
        <h1>Puffin assistant</h1>
        <p style={{ margin: "var(--space-3) 0 var(--space-4)" }}>
          Ask Puffin to do something with your accounts. It acts with your permissions only, and everything it does is written to the audit log.
        </p>
        <Conversation
          mode="assistant" inputLabel="Message to Puffin" sendLabel="Send message"
          examples={["What are my balances?", "Show my last five transactions", "Freeze my card", "Can I get my frozen card unfrozen?"]}
        />
      </div>
      <aside>
        <h2 className="caption" style={{ marginTop: 0 }}>What Puffin can and cannot do</h2>
        <div className="tablewrap">
          <table className="table">
            <thead><tr><th scope="col">Request</th><th scope="col">What happens</th></tr></thead>
            <tbody>{CAN.map((row) => <tr key={row.what}><td className="strong">{row.what}</td><td>{row.how}</td></tr>)}</tbody>
          </table>
        </div>
      </aside>
    </div>
  );
}
