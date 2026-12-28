import type { Metadata } from "next";

import { PageHead } from "@/components/PageHead";
import { Conversation } from "@/components/Conversation";
import { requireUser } from "@/lib/session";

export const metadata: Metadata = { title: "Policy questions" };

export default async function AskPage() {
  await requireUser();
  return (
    <>
      <PageHead title="Policy questions">
        Ask about fees, limits, disputes, card freezing and other PuffinBank policies. Answers come only from the bank&rsquo;s policy documents and name their source. If the documents do not cover it, the answer says so.
      </PageHead>
      <div className="narrow">
      <Conversation
        mode="policy" inputLabel="Your question" sendLabel="Ask question"
        examples={["What does a replacement card cost?", "How long do I have to dispute a transfer?", "Why was my transfer held?"]}
      />
      </div>
    </>
  );
}
