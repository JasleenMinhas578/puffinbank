export type Role = "customer" | "employee" | "admin";

export type User = { id: string; email: string; full_name: string; role: Role; limited?: boolean };

export type Card = {
  id: string; last4: string; status: "active" | "frozen";
  /** Where the newest unfreeze request for this card stands, if there is one. */
  unfreeze_request: "pending" | "approved" | "rejected" | null;
};

export type Account = {
  id: string;
  account_number: string;
  account_type: "checking" | "savings";
  balance_cents: number;
  status: "active" | "frozen";
  cards: Card[];
};

export type TransactionStatus = "pending" | "held" | "completed" | "rejected";

export type Transaction = {
  id: string;
  amount_cents: number;
  status: TransactionStatus;
  created_at: string;
  direction: "in" | "out";
  counterparty_account_number: string;
  counterparty_name: string;
  description: string;
};

export type History = { account: Account; transactions: Transaction[] };

export type TransferResult = {
  id: string;
  status: TransactionStatus;
  amount_cents: number;
  to_account_number: string;
  replayed: boolean;
};

export type FraudAlert = {
  id: string;
  score: number;
  reasons: string[];
  status: "open" | "approved" | "rejected";
  created_at: string;
  transaction_id: string;
  amount_cents: number;
  from_account_number: string;
  from_balance_cents: number;
  from_customer_name: string;
  to_account_number: string;
  to_customer_name: string;
  description: string;
  typical_amount_cents: number;
  sent_to_payee_before: number;
  reviewed_at: string | null;
  reviewed_by_name: string | null;
};

/** What decided one assistant turn. Shown in the chat's "Under the hood" panel. */
export type AgentTrace = {
  role: Role; tools_allowed: number; model_calls: number; provider: string | null;
  input_withheld: boolean; replies_rejected: number; refused: { tool: string; reason: string }[]; ms: number;
};
export type AgentReply = { reply: string; actions: { tool: string; ok: boolean }[]; trace?: AgentTrace };
export type PolicyAnswer = { answer: string; sources: { doc_title: string; section: string }[]; needs_identity?: boolean };

export type Approval = {
  id: string;
  action: string;
  payload: { card_id: string; last4: string; account_number: string };
  status: "pending" | "approved" | "rejected";
  created_at: string;
  requested_for_name: string;
  via_agent: boolean | null;
};

export type AuditEntry = {
  id: string;
  created_at: string;
  actor_name: string | null;
  actor_role: string;
  action: string;
  target_type: string;
  target_id: string | null;
  via_agent: boolean;
  detail: Record<string, unknown>;
  red_flag: boolean;
};

export type AdminSummary = {
  flags: Record<string, number>;
  waiting: { held_transfers: number; unfreeze_requests: number; open_disputes: number; frozen_cards: number };
  repeated_logins: { email: string; attempts: number; last_attempt: string }[];
  models: { provider: string; model: string; calls: number; failed: number; average_ms: number }[];
};

export type Fund = {
  id: string; ticker: string; name: string; kind: string; risk_level: number;
  fee_percent: string; price_cents: number; summary: string;
};
export type Portfolio = {
  total_cents: number;
  holdings: { fund_id: string; ticker: string; name: string; risk_level: number; price_cents: number; units: string; value_cents: number }[];
  orders: { id: string; side: "buy" | "sell"; amount_cents: number; units: string; created_at: string; ticker: string; name: string }[];
};

export type ModelMeasures = {
  precision: number; recall: number; f1: number; false_positive_rate: number; average_precision: number;
  caught: number; missed: number; false_alarms: number; correctly_passed: number;
};
export type ModelOverview = {
  active_version: number | null;
  drift_from_version: number | null;
  recent_transfers: number;
  labels: { usable: number; fraud: number; confirmed_genuine: number; since_training: number };
  weekly: { week: string; transfers: number; held: number; fraud: number }[];
  drift: { input: string; trained_mean: number; recent_mean: number | null; psi: number | null; status: "stable" | "watch" | "drifted" | "not enough data" }[];
  inputs: string[];
  models: {
    version: number; trained_at: string; rows_used: number; fraud_rows: number; active: boolean; trained_by_name: string | null; weights: number[];
    metrics: { model: ModelMeasures; rules: ModelMeasures; train_rows: number; test_rows: number; test_fraud: number };
  }[];
};
