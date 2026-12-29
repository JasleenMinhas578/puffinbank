import Link from "next/link";

export default function NotFound() {
  return (
    <main id="main" className="page">
      <h1>There is no page at this address</h1>
      <p style={{ marginTop: "var(--space-3)", maxWidth: "40rem" }}>The link may be old, or the address may have a typing mistake.</p>
      <p style={{ marginTop: "var(--space-4)" }}><Link href="/" className="button button--primary">Go to the home page</Link></p>
    </main>
  );
}
