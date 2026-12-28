import { Check, CircleDashed, Clock, PauseCircle, Snowflake, X } from "lucide-react";

// One place decides how every status looks: an icon, a word and a color.
// The icon and word carry the meaning, so it still works without color.
const STATUSES = {
  held: { label: "Held for review", Icon: PauseCircle },
  completed: { label: "Completed", Icon: Check },
  rejected: { label: "Rejected", Icon: X },
  pending: { label: "Pending", Icon: Clock },
  active: { label: "Active", Icon: Check },
  frozen: { label: "Frozen", Icon: Snowflake },
  live: { label: "Working now", Icon: Check },
  planned: { label: "Being built", Icon: CircleDashed },
} as const;

export type StatusName = keyof typeof STATUSES;

export function StatusLabel({ status }: { status: StatusName }) {
  const { label, Icon } = STATUSES[status];
  return (
    <span className={`status status--${status}`}>
      <Icon size={14} strokeWidth={2.25} aria-hidden="true" />
      {label}
    </span>
  );
}
