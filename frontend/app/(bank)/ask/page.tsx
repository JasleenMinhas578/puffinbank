import type { Metadata } from "next";

import { Conversation } from "@/components/Conversation";
import { requireUser } from "@/lib/session";

export const metadata: Metadata = { title: "Policy questions" };

export default async function AskPage() {
  await requireUser();
  return (
    <div style={{ maxWidth: "48rem" }}>
      <h1>Policy questions</h1>
      <p style={{ margin: "var(--space-3) 0 var(--space-4)" }}>
        Ask about fees, limits, disputes, card freezing and other PuffinBank policies. Answers come only from the bank&rsquo;s policy documents and name their source. If the documents do not cover it, the answer says so.
      </p>
      <Conversation
        mode="policy" inputLabel="Your question" sendLabel="Ask question"
        examples={["What does a replacement card cost?", "How long do I have to dispute a transfer?", "Why was my transfer held?"]}
      />
    </div>
  );
}
