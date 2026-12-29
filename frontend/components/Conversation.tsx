"use client";

import { useRef, useState, useTransition } from "react";
import { CircleAlert } from "lucide-react";

import { askPolicy, sendToAssistant, type AssistantResult, type Turn } from "@/lib/actions";

type Entry = { who: "You" | "Puffin"; text: string; notes?: string[] };

// One conversation log, used by both the assistant and the policy chatbot.
export function Conversation({ mode, examples, inputLabel, sendLabel }: {
  mode: "assistant" | "policy"; examples: string[]; inputLabel: string; sendLabel: string;
}) {
  const [log, setLog] = useState<Entry[]>([]);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();
  const input = useRef<HTMLTextAreaElement>(null);

  function send(text: string) {
    const message = text.trim();
    if (!message || pending) return;
    setError(null);
    setDraft("");
    const history: Turn[] = log.map((e) => ({ role: e.who === "You" ? "user" : "assistant", content: e.text }));
    setLog((current) => [...current, { who: "You", text: message }]);
    startTransition(async () => {
      const result: AssistantResult = mode === "assistant" ? await sendToAssistant(message, history) : await askPolicy(message);
      if (result.ok) setLog((current) => [...current, { who: "Puffin", text: result.text, notes: result.notes }]);
      else setError(result.error);
      input.current?.focus();
    });
  }

  return (
    <div className="talk">
      <div className="talk__log" role="log" aria-live="polite" aria-label="Conversation">
        {log.length === 0 && !pending ? (
          <div className="empty" style={{ textAlign: "left" }}>
            <strong>Nothing asked yet.</strong>
            Try one of these:
            <ul className="examples">
              {examples.map((example) => (
                <li key={example}><button type="button" className="button button--quiet button--small" onClick={() => send(example)}>{example}</button></li>
              ))}
            </ul>
          </div>
        ) : (
          <dl className="turns">
            {log.map((entry, index) => (
              <div key={index} className="turn" data-who={entry.who}>
                <dt>{entry.who}</dt>
                <dd>
                  <p>{entry.text}</p>
                  {entry.notes && entry.notes.length > 0 && (
                    <ul className="turn__notes">{entry.notes.map((note, n) => <li key={n}>{note}</li>)}</ul>
                  )}
                </dd>
              </div>
            ))}
            {pending && (
              <div className="turn" data-who="Puffin"><dt>Puffin</dt><dd><span className="skeleton" style={{ width: "12rem" }} /><span className="visually-hidden">Working on it…</span></dd></div>
            )}
          </dl>
        )}
      </div>
      {error && <p className="message message--error" role="alert"><CircleAlert size={16} aria-hidden="true" /><span>{error}</span></p>}
      <form className="talk__form" onSubmit={(event) => { event.preventDefault(); send(draft); }}>
        <label htmlFor="message" className="talk__label">{inputLabel}</label>
        <textarea
          id="message" ref={input} className="input" rows={2} maxLength={mode === "assistant" ? 1000 : 500}
          value={draft} onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); send(draft); } }}
        />
        <button type="submit" className="button button--primary" disabled={pending || !draft.trim()}>
          {pending ? "Working…" : sendLabel}
        </button>
      </form>
    </div>
  );
}
