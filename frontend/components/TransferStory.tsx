"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { Pause, Play } from "lucide-react";

// One risky transfer, told in six frames. It plays by itself, and every step is also a button.
const STEPS = [
  { title: "Ava sends $4,800.00", note: "Almost everything in her account, to someone she has never paid.", state: "Request received", tone: "plain" },
  { title: "Who is asking?", note: "Her login is checked, and the account must be hers.", state: "Identity confirmed", tone: "plain" },
  { title: "Lock both accounts", note: "No other transfer can touch this money for a moment.", state: "Accounts locked", tone: "plain" },
  { title: "Score the risk", note: "96% of the balance. New payee. Far above her usual $60.00.", state: "Risk score 0.95", tone: "held" },
  { title: "Hold it", note: "No money moves. An employee sees the reasons and decides.", state: "Held for review", tone: "held" },
  { title: "Write it down", note: "Who, what and when goes in a log nobody can edit.", state: "Logged", tone: "done" },
] as const;

const motionQuery = () => window.matchMedia("(prefers-reduced-motion: reduce)");
function subscribeToMotion(onChange: () => void) {
  const query = motionQuery();
  query.addEventListener("change", onChange);
  return () => query.removeEventListener("change", onChange);
}

export function TransferStory() {
  const [step, setStep] = useState(0);
  // It plays by itself unless the visitor has asked their device for less motion, or pressed pause.
  const reducedMotion = useSyncExternalStore(subscribeToMotion, () => motionQuery().matches, () => true);
  const [choice, setChoice] = useState<boolean | null>(null);
  const playing = choice ?? !reducedMotion;

  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => setStep((current) => (current + 1) % STEPS.length), 2600);
    return () => window.clearInterval(timer);
  }, [playing]);

  const current = STEPS[step];
  return (
    <div className="story">
      <div className="story__stage" data-tone={current.tone} aria-live={playing ? "off" : "polite"}>
        <p className="story__count">Step {step + 1} of {STEPS.length}</p>
        <p className="story__title" key={step}>{current.title}</p>
        <p className="story__note">{current.note}</p>
        <p className="story__state">{current.state}</p>
      </div>
      <ol className="story__steps">
        {STEPS.map((item, index) => (
          <li key={item.title}>
            <button type="button" aria-current={index === step ? "step" : undefined} data-done={index < step}
              onClick={() => { setChoice(false); setStep(index); }}>
              <span>{index + 1}</span>{item.title}
            </button>
          </li>
        ))}
      </ol>
      <button type="button" className="button button--quiet button--small story__play" onClick={() => setChoice(!playing)}>
        {playing ? <><Pause size={16} aria-hidden="true" />Pause the story</> : <><Play size={16} aria-hidden="true" />Play the story</>}
      </button>
    </div>
  );
}
