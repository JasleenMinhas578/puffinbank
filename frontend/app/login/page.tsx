import type { Metadata } from "next";

import { TopBar } from "@/components/TopBar";

import { DemoLogins } from "./DemoLogins";
import { LoginForm } from "./LoginForm";

export const metadata: Metadata = { title: "Log in" };

export default function LoginPage() {
  return (
    <>
      <TopBar />
      <main id="main" className="page">
        <h1 style={{ marginBottom: "var(--space-5)" }}>Log in to PuffinBank</h1>
        <div className="login">
          <LoginForm />
          <DemoLogins />
        </div>
      </main>
    </>
  );
}
