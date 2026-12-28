export type Role = "customer" | "employee" | "admin";

export type User = { id: string; email: string; full_name: string; role: Role };

export type Card = { id: string; last4: string; status: "active" | "frozen" };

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
};
