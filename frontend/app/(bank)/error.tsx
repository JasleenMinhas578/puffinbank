"use client";

import { CircleAlert } from "lucide-react";

// Shown if a page in this folder fails to load, for example when the server is unreachable.
export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <>
      <h1>This page could not be loaded</h1>
      <p className="message message--error" role="alert" style={{ maxWidth: "40rem" }}>
        <CircleAlert size={16} aria-hidden="true" />
        <span>
          PuffinBank could not finish loading this page. Nothing was changed and no money moved.
          {error.digest ? ` Error reference ${error.digest}.` : ""}
        </span>
      </p>
      <button type="button" className="button button--quiet" style={{ marginTop: "var(--space-4)" }} onClick={reset}>
        Load the page again
      </button>
    </>
  );
}
