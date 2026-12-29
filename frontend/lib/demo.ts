// Demo-only logins, created by backend/scripts/seed.py. All data is synthetic.
export const DEMO_PASSWORD = "puffin-demo-2026";
// Demo customers share this PIN for the support chat. Set by backend/scripts/seed.py.
export const DEMO_PIN = "2468";

export const DEMO_LOGINS = [
  { role: "Customer", name: "Ava Lindqvist", email: "ava.lindqvist@puffinbank.example" },
  { role: "Customer", name: "Noah Okafor", email: "noah.okafor@puffinbank.example" },
  { role: "Employee", name: "Dana Whitfield", email: "dana.whitfield@puffinbank.example" },
  { role: "Admin", name: "Renee Solberg", email: "renee.solberg@puffinbank.example" },
] as const;
