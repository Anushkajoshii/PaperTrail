import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ConfidenceMeter, ClaimCard } from "../components/ClaimCard";
import { ProgressView } from "../components/ProgressView";
import { RunDetails } from "../components/RunDetails";
import { ResultsView } from "../components/ResultsView";
import { VerdictBadge } from "../components/VerdictBadge";
import { fixtureCheck, renderWithProviders, viewOf } from "./utils";

describe("VerdictBadge", () => {
  it("shows the label as text, not colour alone", () => {
    render(<VerdictBadge label="contradicted" />);
    expect(screen.getByText("Contradicted")).toBeInTheDocument();
  });
});

describe("ConfidenceMeter", () => {
  it("exposes the value and band to screen readers", () => {
    render(<ConfidenceMeter value={0.82} />);
    const meter = screen.getByRole("meter");
    expect(meter).toHaveAttribute("aria-valuenow", "82");
    expect(meter).toHaveAccessibleName(/High/);
  });
});

describe("ClaimCard", () => {
  it("replaces internal evidence ids with readable source numbers", async () => {
    const claim = fixtureCheck.claims.find((c) => c.claim_type === "return_promise")!;
    const verdict = fixtureCheck.verdicts.find((v) => v.claim_id === claim.id)!;
    const evidence = fixtureCheck.evidence.filter((e) => e.claim_id === claim.id);
    renderWithProviders(<ClaimCard claim={claim} verdict={verdict} evidence={evidence} index={0} />);
    expect(screen.getByText(/Official guidance \(source 1\)/)).toBeInTheDocument();
    expect(screen.queryByText(/evd_/)).not.toBeInTheDocument();
    expect(screen.getByText("Source 1")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Hide details/ }));
    expect(screen.getByRole("button", { name: /Why this verdict/ })).toHaveAttribute("aria-expanded", "false");
  });
});

describe("ResultsView", () => {
  it("summarises verdicts, separates official flags from AI concerns and shows notices", () => {
    renderWithProviders(<ResultsView view={viewOf(fixtureCheck)} />);
    expect(screen.getByRole("heading", { name: /4 claims checked from @demo_finfluencer/ })).toBeInTheDocument();
    const glance = screen.getByRole("region", { name: "At a glance" });
    expect(within(glance).getByText("Misleading")).toBeInTheDocument();
    expect(screen.getByText(/5\b/, { selector: "strong" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Check registration on SEBI's website" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Search SEBI's register/ })).toHaveAttribute("href", "https://www.sebi.gov.in/intermediaries.html");
    expect(screen.getByText("PaperTrail is not financial advice.")).toBeInTheDocument();
    // Most serious verdicts come first: the misleading claim leads the list.
    const claims = screen.getByRole("region", { name: "Claims and verdicts" });
    expect(within(claims).getAllByRole("article")[0]).toHaveTextContent("Misleading");
  });
});

describe("Quoted registration numbers", () => {
  it("shows a quoted INA number with a link to SEBI's own search", () => {
    const url = "https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13";
    const check = { ...fixtureCheck, registration: { ...fixtureCheck.registration, registration_numbers: ["INA000012345"], source_url: url } };
    renderWithProviders(<ResultsView view={viewOf(check)} />);
    expect(screen.getByRole("heading", { name: "Quotes SEBI registration INA000012345" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Search INA000012345 on SEBI's website/ })).toHaveAttribute("href", url);
  });
});

describe("Private creators", () => {
  it("shows an unlisted creator's handle without linking to a public page", () => {
    renderWithProviders(<ResultsView view={viewOf(fixtureCheck, { creator_is_public: false })} />);
    const heading = screen.getByRole("heading", { name: /4 claims checked from @demo_finfluencer/ });
    expect(within(heading).queryByRole("link")).not.toBeInTheDocument();
  });
});

describe("Demo evidence", () => {
  it("labels demo sources and explains that live search was not used", () => {
    renderWithProviders(<ResultsView view={viewOf(fixtureCheck)} />);
    expect(screen.getByRole("status")).toHaveTextContent(/demo evidence, not live web search/);
  });

  it("says when live search is paused for the month", () => {
    renderWithProviders(<ResultsView view={viewOf({ ...fixtureCheck, evidence_mode: "demo_paused" })} />);
    expect(screen.getByRole("status")).toHaveTextContent(/paused until next month/);
  });

  it("shows no banner for live evidence", () => {
    const live = { ...fixtureCheck, evidence_mode: "live" as const, evidence: [] };
    renderWithProviders(<ResultsView view={viewOf(live)} />);
    expect(screen.queryByText(/demo evidence/)).not.toBeInTheDocument();
  });
});

describe("ProgressView", () => {
  it("marks finished, active and waiting steps", () => {
    const running = { ...fixtureCheck, status: "researching" as const, status_detail: "Looking for evidence (round 1)" };
    renderWithProviders(<ProgressView view={viewOf(running)} />);
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "55");
    expect(screen.getByText("Looking for evidence (round 1)")).toBeInTheDocument();
    expect(screen.getByText(/Finding the claims/).textContent).toMatch(/done/);
    expect(screen.getByText(/Weighing the evidence/).textContent).toMatch(/waiting/);
  });
});

describe("ShareBar", () => {
  it("links to the report formats and builds a neutral WhatsApp summary", async () => {
    const { ShareBar, shareText } = await import("../components/ShareBar");
    renderWithProviders(<ShareBar check={fixtureCheck} />);
    expect(screen.getByRole("link", { name: /Save as PDF/ })).toHaveAttribute("href", `/api/checks/${fixtureCheck.id}/report?format=html&print=true`);
    expect(screen.getByRole("link", { name: /Download report/ })).toHaveAttribute("href", expect.stringContaining("download=true"));
    expect(screen.getByRole("link", { name: /Markdown/ })).toHaveAttribute("href", expect.stringContaining("format=md"));
    expect(screen.getByRole("link", { name: /WhatsApp/ }).getAttribute("href")).toMatch(/^https:\/\/wa\.me\/\?text=/);
    const text = shareText(fixtureCheck, "https://papertrail.example/checks/x");
    expect(text).toContain("4 claims checked");
    expect(text).toContain("1 misleading");
    expect(text).toContain("Not financial advice");
    expect(text).not.toMatch(/scam|fraud|liar/i);
  });
});

describe("RunDetails", () => {
  it("shows time per step, free-tier cost and the models used", () => {
    render(<RunDetails metrics={fixtureCheck.metrics} />);
    expect(screen.getByText("$0 (free tier)")).toBeInTheDocument();
    const steps = within(screen.getByRole("list", { name: "Time per step" }));
    expect(steps.getByText("Weighing evidence")).toBeInTheDocument();
    expect(steps.getByText("3.9 s")).toBeInTheDocument();
    expect(screen.getByText(/openai\/gpt-oss-120b/)).toBeInTheDocument();
  });

  it("shows the estimated cost for paid providers", () => {
    render(<RunDetails metrics={{ ...fixtureCheck.metrics, llm_provider: "anthropic", cost_usd: 0.0123 }} />);
    expect(screen.getByText("$0.0123")).toBeInTheDocument();
  });
});
