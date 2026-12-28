import { TopBar } from "@/components/TopBar";
import { requireUser } from "@/lib/session";

// Every page in this folder requires a login. The check runs on the server
// before anything is rendered; the backend checks again on every request.
export default async function BankLayout({ children }: { children: React.ReactNode }) {
  const user = await requireUser();
  return (
    <>
      <TopBar user={user} current={user.role === "customer" ? "/accounts" : "/staff"} />
      <main className="page">{children}</main>
    </>
  );
}
