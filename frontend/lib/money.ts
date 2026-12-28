// Money is always whole cents in integers. These helpers only format it.

const dollars = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
});

/** 621455 -> "$6,214.55" */
export function formatCents(cents: number): string {
  return dollars.format(Math.abs(cents) / 100);
}

/** Money in and out, clearly marked: "+$120.00" or "−$45.99" (a real minus sign). */
export function formatSigned(cents: number, direction: "in" | "out"): string {
  return (direction === "in" ? "+" : "\u2212") + formatCents(cents);
}

/** "250", "250.5", "$1,250.00" -> cents, or null if it is not a valid amount. */
export function parseDollars(input: string): number | null {
  const cleaned = input.replace(/[$,\s]/g, "");
  if (!/^\d{1,9}(\.\d{1,2})?$/.test(cleaned)) return null;
  const [whole, fraction = ""] = cleaned.split(".");
  return Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
}

const ONES = [
  "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
  "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
];
const TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"];

function underThousand(n: number): string {
  const parts: string[] = [];
  if (n >= 100) {
    parts.push(`${ONES[Math.floor(n / 100)]} hundred`);
    n %= 100;
  }
  if (n >= 20) {
    parts.push(TENS[Math.floor(n / 10)] + (n % 10 ? `-${ONES[n % 10]}` : ""));
  } else if (n > 0 || parts.length === 0) {
    parts.push(ONES[n]);
  }
  return parts.join(" ");
}

/** The amount written out the way a cheque does: 25000 -> "Two hundred fifty and 00/100 dollars" */
export function amountInWords(cents: number): string {
  let whole = Math.floor(cents / 100);
  const fraction = String(cents % 100).padStart(2, "0");
  const groups: string[] = [];
  for (const [size, name] of [[1_000_000, "million"], [1_000, "thousand"]] as const) {
    if (whole >= size) {
      groups.push(`${underThousand(Math.floor(whole / size))} ${name}`);
      whole %= size;
    }
  }
  if (whole > 0 || groups.length === 0) groups.push(underThousand(whole));
  const words = groups.join(" ");
  return `${words[0].toUpperCase()}${words.slice(1)} and ${fraction}/100 dollars`;
}

/** A short reference people can read aloud: "TR-3F9A1C2B", from the transaction's ID. */
export function reference(id: string): string {
  return `TR-${id.replace(/-/g, "").slice(0, 8).toUpperCase()}`;
}

const dateTime = new Intl.DateTimeFormat("en-US", {
  day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
  hour12: false, timeZone: "UTC",
});

/** "28 Dec 2026, 14:02 UTC". One time zone everywhere, so times never disagree. */
export function formatDateTime(iso: string): string {
  const p = Object.fromEntries(dateTime.formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
  return `${p.day} ${p.month} ${p.year}, ${p.hour}:${p.minute} UTC`;
}

const day = new Intl.DateTimeFormat("en-US", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const time = new Intl.DateTimeFormat("en-US", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "UTC" });

/** "Monday, December 28, 2026", for grouping a statement by day. */
export function formatDay(iso: string): string {
  return day.format(new Date(iso));
}

/** "14:02", in UTC like every other time in the app. */
export function formatTime(iso: string): string {
  return time.format(new Date(iso));
}

/** The name customers see for each kind of account. */
export const ACCOUNT_TYPE_NAMES = { checking: "Everyday", savings: "Savings" } as const;
