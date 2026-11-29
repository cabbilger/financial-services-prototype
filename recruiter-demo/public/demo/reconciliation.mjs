const secArchive = "https://www.sec.gov/Archives/edgar/data";
export const malibuSource = `${secArchive}/1590976/000159097624000070/exhibit991-4q2024earningre.htm`;
export const malibuPeriod = "2024-06-30";
export const malibuReported = 82_237;
export const malibuRows = [
  { label: "Net (loss) income", value: -56_443 },
  { label: "(Benefit) provision for income taxes", value: -1_342 },
  { label: "Interest (income) expense", value: 1_842 },
  { label: "Depreciation", value: 26_178 },
  { label: "Amortization", value: 6_811 },
  { label: "Goodwill and other intangible asset impairment", value: 88_389, note: "1" },
  { label: "Abandonment of construction in process", value: 8_735, note: "2" },
  { label: "Litigation settlement", value: 0, note: "3" },
  { label: "Professional fees", value: 3_096, note: "4" },
  { label: "Stock-based compensation expense", value: 4_935, note: "5" },
  { label: "Adjustments to tax receivable agreement liability", value: 36, note: "6" },
];

export function filingLink(url, label) {
  return `${url}#:~:text=${encodeURIComponent(label).replaceAll("-", "%2D")}`;
}

export function sumAmounts(values) {
  if (!values.every(Number.isSafeInteger)) throw new TypeError("Expected whole USD thousands");
  const total = values.reduce((sum, value) => sum + value, 0);
  if (!Number.isSafeInteger(total)) throw new RangeError("Reconciliation exceeds safe integer range");
  return total;
}

export function benchmarkCases(axon) {
  const [original, amended, comparative] = axon.records;
  const title = "Axon · FY2024 current liabilities";
  const current = amended.displayed;
  const axonTarget = {
    company: title, metric: "Total current liabilities", amount: current, period: axon.period,
    source: amended.url, sourceLabel: "2024 Form 10-K/A · Item 8, Consolidated Balance Sheets, Dec. 31, 2024 column",
    trace: [
      ["Evidence", "Select the FY2024 reporting date and the amended filing occurrence."],
      ["Computation", `Amended ${current.toLocaleString("en-US")} minus original ${original.displayed.toLocaleString("en-US")} = ${(current - original.displayed).toLocaleString("en-US")} (USD thousands).`],
      ["Cross-check", `The later filing repeats ${comparative.displayed.toLocaleString("en-US")} in its FY2024 comparative column.`],
    ],
  };
  const correctMalibu = malibuRows.map(row => row.value);
  const taxSignFlip = correctMalibu.map((amount, index) => index === 1 ? -amount : amount);
  const omittedImpairment = correctMalibu.filter((_, index) => index !== 5);
  const malibuTarget = {
    company: "Malibu Boats · FY2024 adjusted EBITDA", metric: "Adjusted EBITDA",
    amount: malibuReported, period: malibuPeriod, source: malibuSource,
    sourceLabel: "Exhibit 99.1 · page 10, Fiscal Year Ended June 30, 2024 column",
  };

  function malibuCase(id, name, amounts, diagnosis, evidenceLabel) {
    return {
      id, name, target: malibuTarget, evidenceLabel,
      claim: { amount: sumAmounts(amounts), period: malibuPeriod, source: malibuSource, metric: "Adjusted EBITDA" },
      diagnosis,
      trace: [
        ["Evidence", "Use the FY2024 annual column in the issuer’s reconciliation on page 10."],
        ["Computation", `Candidate inputs: ${amounts.join(" + ")} (USD thousands).`],
        ["Cross-check", `Verified signed bridge: ${correctMalibu.join(" + ")} = ${sumAmounts(correctMalibu).toLocaleString("en-US")}.`],
      ],
    };
  }

  return [
    {
      id: "axon-control", name: "Amended filing selected", target: axonTarget, evidenceLabel: axonTarget.metric,
      claim: { amount: current, period: axon.period, source: amended.url, metric: axonTarget.metric },
      diagnosis: "The selected balance-sheet cell agrees with the amended filing and the later comparative.",
      trace: axonTarget.trace,
    },
    {
      id: "axon-stale", name: "Original filing presented as amended", target: axonTarget, evidenceLabel: axonTarget.metric,
      claim: { amount: original.displayed, period: axon.period, source: original.url, metric: axonTarget.metric },
      diagnosis: "Filing selection. The claim uses the valid original figure but the review calls for the amendment.",
      trace: axonTarget.trace,
    },
    {
      id: "axon-period", name: "Later-year column substituted", target: axonTarget, evidenceLabel: axonTarget.metric,
      claim: { amount: comparative.other_amount, period: `${comparative.other_year}-12-31`, source: comparative.url, metric: axonTarget.metric },
      diagnosis: "Period selection. The candidate reads the current-year column of the later filing for an FY2024 review.",
      trace: axonTarget.trace,
    },
    malibuCase("malibu-control", "Signed EBITDA bridge ties", correctMalibu,
      "The signed sum ties exactly to the issuer’s reported non-GAAP total.", "Reconciliation of Net (Loss) Income to Non-GAAP Adjusted EBITDA"),
    malibuCase("malibu-sign", "Tax benefit treated as an expense", taxSignFlip,
      "Sign handling. The candidate adds a positive tax expense where the issuer reports a negative tax benefit.", "(Benefit) provision for income taxes"),
    malibuCase("malibu-omission", "Impairment add-back omitted", omittedImpairment,
      "Adjustment coverage. The candidate omits the issuer’s impairment add-back. Footnote 1 identifies the charge.", "Reconciliation of Net (Loss) Income to Non-GAAP Adjusted EBITDA"),
  ];
}

export function evaluate({ claim, target }) {
  return [
    { label: "Metric", candidate: claim.metric, expected: target.metric },
    { label: "Reporting period", candidate: claim.period, expected: target.period },
    { label: "Source document", candidate: claim.source, expected: target.source },
    { label: `Exact amount - ${target.unit || "USD thousands"}`, candidate: claim.amount, expected: target.amount },
  ].map(check => ({ ...check, pass: check.candidate === check.expected }));
}
