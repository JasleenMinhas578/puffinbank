"use client";

import Link from "next/link";
import { useActionState, useEffect, useRef, useState, useTransition } from "react";
import { CircleAlert, MessageCircle, SendHorizontal, X } from "lucide-react";

import { askSupport, verifyPin, type PinState } from "@/lib/actions";
import { DEMO_LOGINS, DEMO_PIN } from "@/lib/demo";

type Entry = { who: "You" | "Puffin"; text: string; notes?: string[]; needsIdentity?: boolean };

const EXAMPLES = ["What does a replacement card cost?", "Why would a payment be held?", "What is my balance?"];
const DEMO_EMAIL = DEMO_LOGINS[0].email;

// Email and PIN, shown when a visitor asks for something on an account.
// A separate form, so the PIN goes to the bank's check and is never a chat message.
function PinForm() {
  const [state, action, pending] = useActionState<PinState, FormData>(verifyPin, {});
  return (
    <form action={action} className="pinform">
      <div>
        <label htmlFor="pin-email">Email</label>
        <input id="pin-email" name="email" type="email" className="input" autoComplete="username" defaultValue={state.email ?? DEMO_EMAIL} required />
      </div>
      <div>
        <label htmlFor="pin-code">PIN</label>
        <input id="pin-code" name="pin" type="password" className="input mono" inputMode="numeric" pattern="[0-9]{4,6}" maxLength={6} autoComplete="off" required aria-describedby="pin-hint" />
      </div>
      <p id="pin-hint" className="hint">Demo PIN: <span className="mono">{DEMO_PIN}</span>. A PIN lets you look and freeze a card for 10 minutes. Moving money needs the full login.</p>
      {state.error && <p className="fielderror" role="alert"><CircleAlert size={14} aria-hidden="true" />{state.error}</p>}
      <div className="pinform__actions">
        <button type="submit" className="button button--primary" disabled={pending}>{pending ? "Checking…" : "Verify with PIN"}</button>
        <Link href="/login" className="button button--quiet">Log in with password</Link>
      </div>
    </form>
  );
}

// The customer-service chat on the landing page. Anyone can ask general questions.
// Anything about an account asks who you are first.
export function SupportChat() {
  const [open, setOpen] = useState(false);
  const [log, setLog] = useState<Entry[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();
  const input = useRef<HTMLTextAreaElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const launcher = useRef<HTMLButtonElement>(null);

  useEffect(() => { if (open) input.current?.focus(); }, [open]);
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [log, pending, open]);

  // The launcher only exists while the chat is closed, so focus returns to it after it renders.
  const wasOpen = useRef(false);
  useEffect(() => {
    if (wasOpen.current && !open) launcher.current?.focus();
    wasOpen.current = open;
  }, [open]);

  function close() {
    setOpen(false);
  }

  function send(text: string) {
    const question = text.trim();
    if (!question || pending) return;
    setError(null);
    setDraft("");
    setLog((current) => [...current, { who: "You", text: question }]);
    startTransition(async () => {
      const result = await askSupport(question);
      if (result.ok) setLog((current) => [...current, { who: "Puffin", text: result.text, notes: result.notes, needsIdentity: result.needsIdentity }]);
      else setError(result.error);
    });
  }

  if (!open) {
    return (
      <button ref={launcher} type="button" className="chat-launcher" onClick={() => setOpen(true)} aria-haspopup="dialog">
        <MessageCircle size={20} aria-hidden="true" />
        Chat with support
      </button>
    );
  }

  const lastIndex = log.length - 1;
  return (
    <section className="chat" role="dialog" aria-label="PuffinBank support chat" onKeyDown={(event) => { if (event.key === "Escape") close(); }}>
      <header className="chat__head">
        <div>
          <h2>PuffinBank support</h2>
          <p>General questions, answered from the bank&rsquo;s documents. Account help needs a login or PIN.</p>
        </div>
        <button type="button" className="chat__close" onClick={close} aria-label="Close the support chat"><X size={20} aria-hidden="true" /></button>
      </header>

      <div className="chat__log" role="log" aria-live="polite">
        <div className="bubble bubble--puffin">
          <p>Hello. Ask me about fees, limits, cards, disputes or investing. For anything on your own account I will ask who you are first.</p>
        </div>
        {log.map((entry, index) => (
          <div key={index} className={`bubble ${entry.who === "You" ? "bubble--you" : "bubble--puffin"}`}>
            <span className="visually-hidden">{entry.who}: </span>
            <p>{entry.text}</p>
            {entry.notes && entry.notes.length > 0 && <ul className="bubble__notes">{entry.notes.map((note, n) => <li key={n}>{note}</li>)}</ul>}
            {entry.needsIdentity && index === lastIndex && <PinForm />}
          </div>
        ))}
        {log.length === 0 && (
          <ul className="chat__examples" aria-label="Things to ask">
            {EXAMPLES.map((example) => (
              <li key={example}><button type="button" className="button button--quiet button--small" onClick={() => send(example)}>{example}</button></li>
            ))}
          </ul>
        )}
        {pending && <div className="bubble bubble--puffin"><span className="skeleton chat__typing" /><span className="visually-hidden">Looking that up</span></div>}
        {error && <p className="message message--error" role="alert"><CircleAlert size={16} aria-hidden="true" /><span>{error}</span></p>}
        <div ref={end} />
      </div>

      <form className="chat__form" onSubmit={(event) => { event.preventDefault(); send(draft); }}>
        <label htmlFor="support-message" className="visually-hidden">Message to support</label>
        <textarea
          id="support-message" ref={input} className="input" rows={1} maxLength={500} placeholder="Ask a question"
          value={draft} onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); send(draft); } }}
        />
        <button type="submit" className="button button--primary chat__send" disabled={pending || !draft.trim()} aria-label="Send message">
          <SendHorizontal size={20} aria-hidden="true" />
        </button>
      </form>
    </section>
  );
}
