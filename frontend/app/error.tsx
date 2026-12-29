"use client";

import Link from "next/link";
import { CircleAlert } from "lucide-react";

// Catches failures the signed-in pages cannot catch themselves, such as the server being unreachable
// while the session is checked.
export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <main id="main" className="page">
      <h1>This page could not be loaded</h1>
      <p className="message message--error" role="alert" style={{ maxWidth: "40rem", marginTop: "var(--space-4)" }}>
        <CircleAlert size={16} aria-hidden="true" />
        <span>
          PuffinBank could not finish loading this page. Nothing was changed and no money moved.
          {error.digest ? ` Error reference ${error.digest}.` : ""}
        </span>
      </p>
      <p style={{ display: "flex", gap: "var(--space-3)", marginTop: "var(--space-4)" }}>
        <button type="button" className="button button--primary" onClick={reset}>Load the page again</button>
        <Link href="/" className="button button--quiet">Go to the home page</Link>
      </p>
    </main>
  );
}
