import Link from "next/link";
import { Info } from "lucide-react";

import { ChatWidget } from "@/components/ChatWidget";
import { TopBar } from "@/components/TopBar";
import { requireUser } from "@/lib/session";

// Every page in this folder requires a login. The check runs on the server
// before anything is rendered; the backend checks again on every request.
export default async function BankLayout({ children }: { children: React.ReactNode }) {
  const user = await requireUser();
  return (
    <>
      <TopBar user={user} plain />
      <main id="main" className="page">
        {user.limited && (
          <p className="message message--held pinnote" role="status">
            <Info size={16} aria-hidden="true" />
            <span>You verified with a PIN, so this is a 10-minute session to look and to freeze a card. To send money, invest or open a dispute, <Link href="/login">log in with your password</Link>.</span>
          </p>
        )}
        {children}
      </main>
      <ChatWidget role={user.role} firstName={user.full_name.split(" ")[0]} />
    </>
  );
}
