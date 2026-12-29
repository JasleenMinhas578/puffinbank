"use client";

// The last resort: shown only if the root layout itself fails, so it carries its own html and body.
export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="en">
      <body style={{ fontFamily: "system-ui, sans-serif", padding: "2rem", maxWidth: "40rem" }}>
        <h1>PuffinBank could not load</h1>
        <p>Nothing was changed and no money moved.</p>
        <button type="button" onClick={reset} style={{ marginTop: "1rem", padding: "0.75rem 1.25rem", font: "inherit" }}>Load the page again</button>
      </body>
    </html>
  );
}
