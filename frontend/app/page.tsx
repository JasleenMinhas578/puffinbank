import Link from "next/link";

import { StatusLabel, type StatusName } from "@/components/StatusLabel";
import { TopBar } from "@/components/TopBar";

// Update the status column as each slice ships. Nothing is claimed before it works.
const FEATURES: { name: string; does: string; safeguard: string; status: StatusName }[] = [
  {
    name: "Accounts and transfers",
    does: "Customers see their own balances and history, and send money to another account.",
    safeguard: "A transfer happens completely or not at all, and sending the same request twice never pays twice.",
    status: "live",
  },
  {
    name: "Fraud check",
    does: "Every transfer is scored for risk before any money moves.",
    safeguard: "A risky transfer is held, with reasons, until a bank employee approves or rejects it.",
    status: "live",
  },
  {
    name: "Policy chatbot",
    does: "Answers questions about fees, limits and disputes by searching the bank's own documents two ways: by meaning and by exact words.",
    safeguard: "It cites the document for each claim and says so when the answer is not there.",
    status: "live",
  },
  {
    name: "Assistant",
    does: "Carries out requests in a chat: checks balances, lists transactions, freezes a card, opens a dispute.",
    safeguard: "It has only that customer's permissions, it cannot send money, unfreezing a card waits for an employee, and every action is logged.",
    status: "live",
  },
];

const STACK = [
  { job: "Website", tool: "Next.js and TypeScript", why: "Runs natively on Vercel" },
  { job: "Server", tool: "Python and FastAPI", why: "One language for the API, the model and the assistant" },
  { job: "Database", tool: "Postgres with pgvector, on Neon", why: "One database for accounts, document search and logs" },
  { job: "Login", tool: "Signed tokens and hashed passwords", why: "Standard and easy to explain" },
  { job: "Document search", tool: "Hybrid search: pgvector and Postgres full-text", why: "Meaning finds reworded questions, keywords find exact terms" },
  { job: "Fraud check", tool: "Interim rules now, scikit-learn model next", why: "Both sit behind one function, so swapping is a small change" },
  { job: "Language models", tool: "Groq and Google Gemini", why: "Two providers, so one can cover for the other" },
  { job: "Assistant", tool: "A hand-written tool-calling loop", why: "Six steps at most, and every limit is enforced in code" },
  { job: "Hosting and tests", tool: "Vercel, pytest and GitHub Actions", why: "All on free plans" },
];

export default function LandingPage() {
  return (
    <>
      <TopBar />
      <main className="page">
        <div className="intro">
          <div>
            <h1>A fictional bank where AI does real work, safely.</h1>
            <p>
              PuffinBank is a portfolio project. It shows three AI features working inside a bank, each one
              behind the same permission checks, human approvals and audit log as everything else.
            </p>
            <p className="muted">No real customers, accounts or money. Every name and number here is made up.</p>
            <Link href="/login" className="button button--primary">Log in to the demo</Link>
          </div>
          <div>
            <p className="caption" id="steps-title" style={{ marginTop: 0 }}>What happens when a customer sends $250.00</p>
            <ol className="steps" aria-labelledby="steps-title">
              <li><div><strong>The bank checks who is asking.</strong>Only the owner of an account can send from it.</div></li>
              <li><div><strong>Both accounts are locked for a moment.</strong>Two transfers can never spend the same money.</div></li>
              <li><div><strong>The fraud check scores the transfer.</strong>This happens before any money moves.</div></li>
              <li>
                <div>
                  <strong>The transfer goes one of two ways.</strong>
                  <div className="branch">
                    <span><StatusLabel status="completed" /> · the money moves</span>
                    <span><StatusLabel status="held" /> · an employee decides</span>
                  </div>
                </div>
              </li>
              <li><div><strong>The action is written to the audit log.</strong>Who did what, when, and whether AI was involved.</div></li>
            </ol>
          </div>
        </div>

        <section className="section" aria-labelledby="features-title">
          <h2 id="features-title">What the bank does, and how each part stays safe</h2>
          <div className="tablewrap">
            <table className="table">
              <thead>
                <tr><th scope="col">Feature</th><th scope="col">What it does</th><th scope="col">The safeguard</th><th scope="col">In this demo</th></tr>
              </thead>
              <tbody>
                {FEATURES.map((feature) => (
                  <tr key={feature.name}>
                    <th scope="row" className="nowrap" style={{ fontSize: "var(--text-base)", color: "var(--color-ink)", borderBottom: "var(--border)", verticalAlign: "top" }}>{feature.name}</th>
                    <td>{feature.does}</td>
                    <td>{feature.safeguard}</td>
                    <td><StatusLabel status={feature.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="section" aria-labelledby="search-title">
          <h2 id="search-title">How a policy question gets answered</h2>
          <ol className="steps" aria-labelledby="search-title" style={{ maxWidth: "44rem" }}>
            <li><div><strong>Search by meaning.</strong>The question is turned into numbers and compared with every policy section, so &ldquo;blocked card&rdquo; finds the section on frozen cards.</div></li>
            <li><div><strong>Search by exact words.</strong>A keyword search runs over the same sections, so terms such as &ldquo;60 days&rdquo; or a fee name are not missed.</div></li>
            <li><div><strong>Merge the two rankings.</strong>Sections that rank well in either search rise to the top. The best five go to the model.</div></li>
            <li><div><strong>Answer from those sections only.</strong>The reply names its source. If the sections do not hold the answer, it says so instead of guessing.</div></li>
          </ol>
        </section>

        <section className="section" aria-labelledby="stack-title">
          <h2 id="stack-title">Built with</h2>
          <div className="tablewrap">
            <table className="table">
              <thead>
                <tr><th scope="col">Job</th><th scope="col">Tool</th><th scope="col">Why this one</th></tr>
              </thead>
              <tbody>
                {STACK.map((row) => (
                  <tr key={row.job}>
                    <td className="nowrap muted">{row.job}</td>
                    <td className="strong">{row.tool}</td>
                    <td>{row.why}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <footer className="footer">
          PuffinBank is a fictional demo with synthetic data. It is not a bank and holds no real money.
        </footer>
      </main>
    </>
  );
}
