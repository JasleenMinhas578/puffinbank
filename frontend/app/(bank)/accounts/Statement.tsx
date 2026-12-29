"use client";

import { useState } from "react";

import { StatusLabel } from "@/components/StatusLabel";
import { formatDay, formatSigned, formatTime, reference } from "@/lib/money";
import type { Transaction } from "@/lib/types";

const DAY = 24 * 60 * 60 * 1000;

// The statement for one account, grouped by day, with filters that work as you type.
// `asOf` is the server's clock when the page was made, so "last 7 days" means the same thing for everyone.
export function Statement({ transactions, asOf }: { transactions: Transaction[]; asOf: number }) {
  const [search, setSearch] = useState("");
  const [direction, setDirection] = useState("all");
  const [status, setStatus] = useState("all");
  const [days, setDays] = useState("all");
  const [size, setSize] = useState(10);
  const [page, setPage] = useState(1);

  const words = search.trim().toLowerCase();
  const shown = transactions.filter((t) =>
    (direction === "all" || t.direction === direction) &&
    (status === "all" || t.status === status) &&
    (days === "all" || new Date(t.created_at).getTime() >= asOf - Number(days) * DAY) &&
    (!words || `${t.counterparty_name} ${t.description} ${t.counterparty_account_number} ${reference(t.id)}`.toLowerCase().includes(words)));

  // One page at a time. Changing a filter goes back to the first page.
  const pages = Math.max(1, Math.ceil(shown.length / size));
  const current = Math.min(page, pages);
  const onPage = shown.slice((current - 1) * size, current * size);
  const byDay = new Map<string, Transaction[]>();
  for (const t of onPage) {
    const day = formatDay(t.created_at);
    byDay.set(day, [...(byDay.get(day) ?? []), t]);
  }
  const filtered = shown.length !== transactions.length;

  return (
    <>
      <div className="filterbar" role="search" aria-label="Filter transactions">
        <div className="filterbar__search">
          <label htmlFor="statement-search">Search</label>
          <input id="statement-search" className="input" type="search" placeholder="Name, description or reference" value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} />
        </div>
        <div>
          <label htmlFor="statement-direction">Show</label>
          <select id="statement-direction" className="input" value={direction} onChange={(event) => { setDirection(event.target.value); setPage(1); }}>
            <option value="all">Money in and out</option><option value="in">Money in</option><option value="out">Money out</option>
          </select>
        </div>
        <div>
          <label htmlFor="statement-status">Status</label>
          <select id="statement-status" className="input" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }}>
            <option value="all">Any status</option><option value="completed">Completed</option><option value="held">Held for review</option><option value="rejected">Rejected</option>
          </select>
        </div>
        <div>
          <label htmlFor="statement-days">Period</label>
          <select id="statement-days" className="input" value={days} onChange={(event) => { setDays(event.target.value); setPage(1); }}>
            <option value="all">All dates</option><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option>
          </select>
        </div>
      </div>
      <p className="hint" aria-live="polite">
        {filtered ? `${shown.length} of ${transactions.length} transactions match.` : `${transactions.length} transactions, newest first.`} Times are in UTC.
        {filtered && <> <button type="button" className="linkbutton" onClick={() => { setSearch(""); setDirection("all"); setStatus("all"); setDays("all"); setPage(1); }}>Clear filters</button></>}
      </p>
      <div className="tablewrap">
        {transactions.length === 0 ? (
          <p className="empty"><strong>No transactions on this account yet.</strong>Money you send or receive will appear here.</p>
        ) : shown.length === 0 ? (
          <p className="empty"><strong>Nothing matches these filters.</strong>Try a wider period or clear the search.</p>
        ) : (
          <table className="table statement">
            <thead>
              <tr><th scope="col">Time</th><th scope="col">Details</th><th scope="col">Status</th><th scope="col" className="num">Amount</th></tr>
            </thead>
            {[...byDay.entries()].map(([day, rows]) => (
              <tbody key={day}>
                <tr className="dayrow"><th colSpan={4} scope="rowgroup">{day}</th></tr>
                {rows.map((t) => (
                  <tr key={t.id} data-status={t.status}>
                    <td className="nowrap muted">{formatTime(t.created_at)}</td>
                    <td>
                      <span className="strong">{t.direction === "out" ? "To " : "From "}{t.counterparty_name}</span>
                      <div className="muted">
                        {t.description && <>{t.description} · </>}
                        <span className="mono">{t.counterparty_account_number}</span> · <span className="mono">{reference(t.id)}</span>
                      </div>
                    </td>
                    <td><StatusLabel status={t.status} /></td>
                    <td className={`num strong ${t.direction === "in" ? "money--in" : ""}`}>{formatSigned(t.amount_cents, t.direction)}</td>
                  </tr>
                ))}
              </tbody>
            ))}
          </table>
        )}
      </div>
      {shown.length > 0 && (
        <div className="pages">
          <button type="button" className="button button--quiet button--small" disabled={current <= 1} onClick={() => setPage(current - 1)}>Previous</button>
          <span aria-live="polite">Page {current} of {pages}</span>
          <button type="button" className="button button--quiet button--small" disabled={current >= pages} onClick={() => setPage(current + 1)}>Next</button>
          <label className="pages__size">
            Show
            <select className="input" value={size} onChange={(event) => { setSize(Number(event.target.value)); setPage(1); }}>
              <option value={10}>10 a page</option><option value={25}>25 a page</option><option value={50}>50 a page</option>
            </select>
          </label>
        </div>
      )}
    </>
  );
}
