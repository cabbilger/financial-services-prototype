import { showCheck } from "./icons.mjs";

﻿const find = selector => document.querySelector(selector);
const format = new Intl.NumberFormat("en-US");
const definitions = {
  basic: "Operating cash flow less cash purchases of property and equipment, net of proceeds and incentives.",
  repayments: "Free cash flow less principal repayments of finance leases and financing obligations.",
  equipment: "Free cash flow less equipment acquired under finance leases, other finance lease principal repayments, and financing obligations."
};
function element(tag, text, className) { const node = document.createElement(tag); node.textContent = text; if (className) node.className = className; return node; }
async function start() {
  const response = await fetch("/demo/amazon-review.json");
  if (!response.ok) throw new Error("Evidence unavailable");
  const evidence = await response.json();
  const references = [];
  const target = evidence.measures.find(measure => measure.id === evidence.requested_measure_id);
  const { operating_cash_flow, cash_capex, lease_principal, financing_principal } = evidence.inputs;
  showCheck('definition', target?.id === 'repayments' && target.label === definitions.repayments.slice(0, -1));
  showCheck('arithmetic', operating_cash_flow + cash_capex + lease_principal + financing_principal === target?.amount);
  function inspect(measure, moveFocus = false) {
    for (const [id, button] of references) button.setAttribute("aria-pressed", String(id === measure.id));
    find("#source-cell").replaceChildren(element("dt", measure.label), element("dd", `$${format.format(measure.amount)} million`, "amount"), element("dd", "Year ended December 31, 2024 · annual column", "meta"));
    find("#source-definition").textContent = definitions[measure.id];
    find("#source-link").href = evidence.source_url + "#:~:text=" + encodeURIComponent(measure.label);
    if (moveFocus) find("#source-panel").focus();
  }
  find("#source-location").textContent = evidence.location;
  find("#source-accession").textContent = evidence.accession;
  for (const measure of evidence.measures) {
    const button = element("button", "", "measure-row"); button.type = "button";
    button.append(element("span", measure.label), element("strong", `$${format.format(measure.amount)}M`));
    button.addEventListener("click", () => inspect(measure, true)); references.push([measure.id, button]); find("#measures").append(button);
  }
  find("#check-answer").addEventListener("click", () => {
    const target = evidence.measures.find(m => m.id === evidence.requested_measure_id);
    const candidate = evidence.measures.find(m => m.id === evidence.candidate.measure_id);
    const verdict = find("#verdict"); verdict.hidden = false;
    verdict.textContent = `Definition mismatch: $${format.format(candidate.amount)} million is ${candidate.label}. The requested measure is $${format.format(target.amount)} million; the candidate overstates it by $${format.format(candidate.amount - target.amount)} million.`;
    inspect(target, true);
  });
  inspect(evidence.measures.find(m => m.id === evidence.requested_measure_id));
  find("#review").hidden = false;
}
start().catch(() => { find("#load-error").hidden = false; });
