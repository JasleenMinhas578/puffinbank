import Link from "next/link";

import { StatusLabel } from "@/components/StatusLabel";
import { BeakLine, TopBar } from "@/components/TopBar";

const STACK = [
  { job: "Website", tool: "Next.js and TypeScript", why: "Runs natively on Vercel" },
  { job: "Server", tool: "Python and FastAPI", why: "One language for the API, the fraud check and the assistant" },
  { job: "Database", tool: "Postgres with pgvector, on Neon", why: "One database for accounts, document search and logs" },
  { job: "Login", tool: "Signed tokens and hashed passwords", why: "Standard and easy to explain" },
  { job: "Document search", tool: "Hybrid search: pgvector and Postgres full-text", why: "Meaning finds reworded questions, keywords find exact terms" },
  { job: "Fraud check", tool: "Interim rules now, scikit-learn model next", why: "Both sit behind one function, so swapping is a small change" },
  { job: "Language models", tool: "Google Gemini and Groq", why: "Two providers, so one can cover for the other" },
  { job: "Assistant", tool: "A hand-written tool-calling loop", why: "Six steps at most, and every limit is enforced in code" },
  { job: "Hosting and tests", tool: "Vercel, pytest and GitHub Actions", why: "All on free plans" },
];

const CAN = [
  { what: "Check balances and list transactions", how: "Straight away" },
  { what: "Freeze a card or open a dispute", how: "Straight away, as that customer only" },
  { what: "Unfreeze a card", how: "Sends a request. An employee decides" },
  { what: "Send money", how: "Never. There is no tool for it" },
];

export default function LandingPage() {
  return (
    <>
      <TopBar plain links={[{ href: "#stack", label: "Built with" }]} />
      <main>
        <div className="hero on-black">
          <div className="hero__inner">
            <div>
              <h1>AI that works inside the bank&rsquo;s rules.</h1>
              <p>
                PuffinBank is a fictional bank with three AI features. Each one sits behind the same permission
                checks, human approvals and audit log as the people who work there.
              </p>
              <Link href="/login" className="button button--primary">Log in to the demo</Link>
              <p className="hero__small">A portfolio project. No real customers, accounts or money.</p>
            </div>
            <ul className="beak" aria-label="The three AI features">
              <li><a href="#fraud"><div><strong>Fraud check</strong><span>Scores every transfer before money moves.</span></div></a></li>
              <li><a href="#answers"><div><strong>Policy answers</strong><span>Replies from the bank&rsquo;s documents, with the source.</span></div></a></li>
              <li><a href="#assistant"><div><strong>Assistant</strong><span>Acts for a customer, never beyond them.</span></div></a></li>
            </ul>
          </div>
        </div>

        <div className="page page--flush">
          <section className="feature" id="fraud" aria-labelledby="fraud-title">
            <div>
              <span className="tab tab--orange" aria-hidden="true" />
              <h2 id="fraud-title">Every transfer is checked before money moves.</h2>
              <p>Customers see their own balances and history, and send money to another account. Each transfer gets a risk score first.</p>
              <p className="safeguard"><strong>The safeguard</strong>A risky transfer is held, with reasons, until a bank employee approves or rejects it. A transfer happens completely or not at all, and sending the same request twice never pays twice.</p>
            </div>
            <div>
              <p className="caption caption--first" id="steps-title">What happens when a customer sends money, for example $250.00</p>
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
          </section>

          <section className="feature" id="answers" aria-labelledby="answers-title">
            <div>
              <span className="tab tab--yellow" aria-hidden="true" />
              <h2 id="answers-title">Policy answers come from the bank&rsquo;s own documents.</h2>
              <p>Ask about fees, limits, disputes or card freezing. The chatbot searches ten policy documents two ways at once, by meaning and by exact words.</p>
              <p className="safeguard"><strong>The safeguard</strong>Every answer names the section it came from. If the documents do not cover the question, it says so instead of guessing.</p>
            </div>
            <div>
              <p className="caption caption--first" id="search-title">How a question gets answered</p>
              <ol className="steps" aria-labelledby="search-title">
                <li><div><strong>Search by meaning.</strong>The question is turned into numbers and compared with every policy section, so &ldquo;blocked card&rdquo; finds the section on frozen cards.</div></li>
                <li><div><strong>Search by exact words.</strong>A keyword search runs over the same sections, so &ldquo;60 days&rdquo; or a fee name is not missed.</div></li>
                <li><div><strong>Merge the two rankings.</strong>Sections that rank well in either search rise to the top. The best five go to the model.</div></li>
                <li><div><strong>Answer from those sections only.</strong>The reply names its source, or says the documents do not hold the answer.</div></li>
              </ol>
            </div>
          </section>

          <section className="feature" id="assistant" aria-labelledby="assistant-title">
            <div>
              <span className="tab tab--slate" aria-hidden="true" />
              <h2 id="assistant-title">The assistant can act, but only as far as its customer can.</h2>
              <p>In a chat, a customer can ask Puffin to check a balance, freeze a card or open a dispute. It uses the same checks as the rest of the bank.</p>
              <p className="safeguard"><strong>The safeguard</strong>It has only that customer&rsquo;s permissions, risky actions wait for a person, and every action is logged as coming through the assistant.</p>
            </div>
            <div>
              <p className="caption caption--first" id="can-title">What it can and cannot do</p>
              <div className="tablewrap">
                <table className="table" aria-labelledby="can-title">
                  <thead><tr><th scope="col">Request</th><th scope="col">What happens</th></tr></thead>
                  <tbody>{CAN.map((row) => <tr key={row.what}><th scope="row">{row.what}</th><td>{row.how}</td></tr>)}</tbody>
                </table>
              </div>
            </div>
          </section>

          <section className="section section--big" id="stack" aria-labelledby="stack-title">
            <h2 id="stack-title">Built with</h2>
            <div className="tablewrap">
              <table className="table table--stack">
                <thead><tr><th scope="col">Job</th><th scope="col">Tool</th><th scope="col">Why this one</th></tr></thead>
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
        </div>

        <div className="closing on-black">
          <BeakLine />
          <div className="closing__inner">
            <div>
              <h2>See it work with a demo login.</h2>
              <p>One click logs you in as a customer, an employee or an admin. Everything in it is made up.</p>
            </div>
            <Link href="/login" className="button button--primary">Log in to the demo</Link>
          </div>
        </div>
      </main>
    </>
  );
}
