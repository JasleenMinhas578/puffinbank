import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { randomUUID } from "node:crypto";

import { PageHead } from "@/components/PageHead";
import { api } from "@/lib/api";
import { formatCents, formatDateTime } from "@/lib/money";
import { requireUser } from "@/lib/session";
import type { Account, Fund, Portfolio } from "@/lib/types";

import { AskPuffinButton } from "../accounts/CardControl";
import { OrderForm } from "./OrderForm";

export const metadata: Metadata = { title: "Invest" };

const RISK = ["", "Lowest", "Low", "Medium", "High", "Highest"];

export default async function InvestPage() {
  const user = await requireUser();
  if (user.role !== "customer") redirect("/staff");
  const [funds, portfolio, accounts] = await Promise.all([
    api<Fund[]>("/funds"), api<Portfolio>("/portfolio"), api<Account[]>("/accounts"),
  ]);

  return (
    <>
      <PageHead title="Invest">Made-up funds with made-up prices. Puffin can explain them, but only you can place an order.</PageHead>
      <div className="split">
        <div>
          <div className="statement__head">
            <h2>Your investments</h2>
            <dl className="inout"><div><dt>Total value</dt><dd>{formatCents(portfolio.total_cents)}</dd></div></dl>
          </div>
          <div className="tablewrap">
            {portfolio.holdings.length === 0 ? (
              <p className="empty"><strong>You do not hold any funds yet.</strong>Choose a fund below and place a buy order.</p>
            ) : (
              <table className="table">
                <thead><tr><th scope="col">Fund</th><th scope="col">Risk</th><th scope="col" className="num">Units</th><th scope="col" className="num">Price</th><th scope="col" className="num">Value</th></tr></thead>
                <tbody>
                  {portfolio.holdings.map((holding) => (
                    <tr key={holding.fund_id}>
                      <td><span className="strong">{holding.name}</span><div className="mono muted">{holding.ticker}</div></td>
                      <td>{holding.risk_level} of 5</td>
                      <td className="num">{Number(holding.units).toFixed(4)}</td>
                      <td className="num">{formatCents(holding.price_cents)}</td>
                      <td className="num strong">{formatCents(holding.value_cents)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div className="statement__head statement__head--gap">
            <h2>Funds you can choose</h2>
            <AskPuffinButton label="Ask Puffin about a fund" />
          </div>
          <ul className="cards cards--two">
            {funds.map((fund) => (
              <li key={fund.id} className="card">
                <h3>{fund.name}</h3>
                <p className="mono muted">{fund.ticker} · {fund.kind}</p>
                <p>{fund.summary}</p>
                <p className="risk">
                  <span className="risk__dots" role="img" aria-label={`Risk level ${fund.risk_level} of 5`}>
                    {[1, 2, 3, 4, 5].map((level) => <span key={level} data-on={level <= fund.risk_level} />)}
                  </span>
                  {RISK[fund.risk_level]} risk
                </p>
                <dl className="card__facts">
                  <div><dt>Price per unit</dt><dd>{formatCents(fund.price_cents)}</dd></div>
                  <div><dt>Yearly fee</dt><dd>{Number(fund.fee_percent).toFixed(2)}%</dd></div>
                </dl>
              </li>
            ))}
          </ul>

          <h2 className="caption">Your orders</h2>
          <div className="tablewrap">
            {portfolio.orders.length === 0 ? (
              <p className="empty"><strong>No orders yet.</strong>Orders you place appear here.</p>
            ) : (
              <table className="table">
                <thead><tr><th scope="col">When</th><th scope="col">Order</th><th scope="col">Fund</th><th scope="col" className="num">Units</th><th scope="col" className="num">Amount</th></tr></thead>
                <tbody>
                  {portfolio.orders.map((order) => (
                    <tr key={order.id}>
                      <td className="nowrap">{formatDateTime(order.created_at)}</td>
                      <td>{order.side === "buy" ? "Bought" : "Sold"}</td>
                      <td>{order.name}</td>
                      <td className="num">{Number(order.units).toFixed(4)}</td>
                      <td className="num strong">{formatCents(order.amount_cents)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
          <p className="hint">This is not investment advice. PuffinBank and its assistant explain funds but never tell you what to buy.</p>
        </div>

        <OrderForm funds={funds} accounts={accounts} requestKey={randomUUID()} />
      </div>
    </>
  );
}
