"use client";

import { useActionState } from "react";
import { CircleAlert } from "lucide-react";

import { manageModel, type ModelState } from "@/lib/actions";

/** One button that trains a model or changes which scorer is live. */
export function ModelButton({ step, version, label, pendingLabel, primary }: {
  step: "train" | "use" | "rules"; version?: number; label: string; pendingLabel: string; primary?: boolean;
}) {
  const [state, action, pending] = useActionState<ModelState, FormData>(manageModel, {});
  return (
    <form action={action} className="modelbutton">
      <input type="hidden" name="step" value={step} />
      {version !== undefined && <input type="hidden" name="version" value={version} />}
      <button type="submit" className={`button ${primary ? "button--primary" : "button--quiet"}`} disabled={pending}>
        {pending ? pendingLabel : label}
      </button>
      {state.error && <p className="fielderror" role="alert"><CircleAlert size={14} aria-hidden="true" />{state.error}</p>}
      {state.done && <p className="hint" role="status">{state.done}</p>}
    </form>
  );
}
