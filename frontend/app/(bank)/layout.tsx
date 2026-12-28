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
      <main className="page">{children}</main>
      <ChatWidget role={user.role} firstName={user.full_name.split(" ")[0]} />
    </>
  );
}
