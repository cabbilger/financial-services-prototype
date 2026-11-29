import { showCheck, status as checkStatus } from "./icons.mjs";
import { filingLink, malibuReported, malibuRows, malibuSource, sumAmounts } from "./reconciliation.mjs";

const money = new Intl.NumberFormat("en-US");
const total = sumAmounts(malibuRows.map(row => row.value));
const reported = { label: "Adjusted EBITDA", value: malibuReported };
const status = document.querySelector("#bridge-status");
const references = [];

function element(tag, copy, className) {
  const node = document.createElement(tag);
  node.textContent = copy;
  if (className) node.className = className;
  return node;
}

function showSource(row) {
  const cell = document.querySelector("#source-cell");
  for (const [reference, button] of references) {
    button.setAttribute("aria-pressed", String(reference === row));
  }
  cell.replaceChildren(
    element("dt", row.label),
    element("dd", `${money.format(row.value)} USD thousands`, "amount"),
    element("dd", `FY ended June 30, 2024 · annual column${row.note ? ` · Footnote ${row.note}` : ""}`, "meta"),
  );
  // Name and column above identify the exact cell even if text fragments are unavailable.
  document.querySelector("#source-link").href = filingLink(
    malibuSource, "Reconciliation of Net (Loss) Income to Non-GAAP Adjusted EBITDA",
  );
}

for (const [label, value] of [
  ["GAAP net loss", malibuRows[0].value], ["Calculated adjusted EBITDA", total],
]) {
  const card = element("div", "", "metric");
  card.append(element("p", label), element("strong", `${value < 0 ? "−" : ""}$${(Math.abs(value) / 1000).toFixed(3)}M`));
  document.querySelector("#headline").append(card);
}
for (const row of [...malibuRows, reported]) {
  const tr = element("tr", "", row === reported ? "total-row" : "");
  const label = element("th", row.label);
  label.scope = "row";
  const amount = element("td", "", "amount");
  const button = element("button", money.format(row.value), "citation");
  button.type = "button";
  button.setAttribute("aria-label", `Inspect ${row.label}: ${money.format(row.value)} USD thousands`);
  references.push([row, button]);
  button.addEventListener("click", () => {
    showSource(row);
    document.querySelector("#source-panel").focus();
  });
  amount.append(button);
  tr.append(label, amount);
  document.querySelector("#bridge-rows").append(tr);
}
showSource(reported);
showCheck('arithmetic', total === malibuReported);
status.replaceChildren(checkStatus(total === malibuReported ? 'pass' : 'fail',
  total === malibuReported ? 'Ties to filing' : 'Reconciliation mismatch'));
status.classList.toggle("warn", total !== malibuReported);
document.querySelector("#headline").hidden = false;
document.querySelector("#bridge").hidden = false;
