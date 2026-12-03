import { FlaskConical } from "lucide-react";
import type { LedgerStatus } from "../api/types";
import { LedgerStatusBadge } from "./LedgerList";

type Example = {
  creator: string;
  ticker: string;
  target: string;
  by: string;
  quote: string;
  status: LedgerStatus;
  start: string;
  outcome: string;
};

/** Fictional creators and companies, shown only while the public ledger is empty. */
export const LEDGER_EXAMPLES: Example[] = [
  {
    creator: "@example_trader",
    ticker: "EXAMPLEAUTO",
    target: "₹1,200",
    by: "31 Mar 2026",
    quote: "EXAMPLEAUTO ka target ₹1200, March tak pakka.",
    status: "missed",
    start: "₹940",
    outcome: "Closest: ₹1,085. The deadline passed below the target.",
  },
  {
    creator: "@sample_markets",
    ticker: "SAMPLEBANK",
    target: "₹620",
    by: "30 Jun 2026",
    quote: "SAMPLEBANK will touch 620 before June.",
    status: "hit",
    start: "₹540",
    outcome: "Reached ₹624 on 12 May 2026, before the deadline.",
  },
  {
    creator: "@demo_investor",
    ticker: "DEMOINFRA",
    target: "₹310",
    by: "90 days (no deadline given)",
    quote: "DEMOINFRA 310 jayega, hold karo.",
    status: "open",
    start: "₹265",
    outcome: "Still running: checked every weekday after market close.",
  },
];

export function LedgerExamples() {
  return (
    <section className="mt-6" aria-labelledby="examples-title">
      <div className="flex gap-3 rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-4 text-sm leading-relaxed text-slate-700">
        <FlaskConical className="mt-0.5 h-5 w-5 shrink-0 text-brand-600" aria-hidden="true" />
        <div>
          <h2 id="examples-title" className="font-semibold text-ink">
            Examples: what tracked calls look like
          </h2>
          <p className="mt-1">
            Checks are private by default, and no creator is on the reviewed public list yet, so there are no public calls to show. The three below are{" "}
            <strong>fictional</strong>: made-up creators, companies and prices.
          </p>
        </div>
      </div>
      <ul className="mt-3 space-y-3" aria-label="Example stock calls (fictional)">
        {LEDGER_EXAMPLES.map((e) => (
          <li key={e.ticker} className="card p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-semibold">
                {e.ticker} · reaches {e.target}
                <span className="font-normal text-slate-600"> by {e.by}</span>
                <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">Example</span>
              </p>
              <LedgerStatusBadge status={e.status} />
            </div>
            <p className="mt-2 text-sm italic text-slate-600">“{e.quote}”</p>
            <p className="mt-2 text-xs text-slate-600">
              {e.creator} (fictional) · Starting price {e.start} · {e.outcome}
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}
