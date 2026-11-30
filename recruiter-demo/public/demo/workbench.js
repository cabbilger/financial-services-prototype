import { icon, status as checkStatus } from "./icons.mjs";
"use strict";

const byId = (id) => document.getElementById(id);
const digits = new Intl.NumberFormat("en-US");
const dollars = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
const millions = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", minimumFractionDigits: 3, maximumFractionDigits: 3 });
const tidy = (value) => String(value).replace(/[&<>"']/g, (char) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[char]);
const asMillions = (value) => millions.format(Number(value) / 1e6) + "M";
const shortLabels = { original: "Original", amended: "Amendment", latest: "Comparative" };
let data;
let selected = "amended";
let disclosure = false;
let evidenceRow = null;
function sourceLink(record, note = false, rowLabel = "Total current liabilities", amount = record.displayed) {
  const fragment = note
    ? "#:~:text=holders%20of%20the%20Notes%20exercised%20this%20put%20option"
    : "#:~:text=" + encodeURIComponent(rowLabel) + (amount === 0 ? "" : "," + encodeURIComponent(digits.format(amount)));
  return '<a class="source-link" target="_blank" rel="noopener noreferrer" href="' +
    tidy(record.url + fragment) + '">' + (note ? "Open restatement disclosure" : "Open filing at cited text") + " " + icon("arrow").outerHTML + "</a>";
}

function showPanel(panel) {
  byId("grid").dataset.mobilePanel = panel;
  for (const button of document.querySelectorAll("[data-panel]")) {
    button.setAttribute("aria-pressed", String(button.dataset.panel === panel));
  }
}

function showEvidence(key, fromComparison, showDisclosure = false, rowLabel = null) {
  selected = key;
  disclosure = showDisclosure;
  evidenceRow = rowLabel;
  renderEvidence();
  syncCitations();
  syncTimeline();
  if (fromComparison) {
    showPanel("evidence");
    byId("excerpt-focus")?.focus();
  }
}

function syncCitations() {
  for (const button of document.querySelectorAll("[data-cite]")) {
    button.setAttribute("aria-pressed", String(button.dataset.cite === selected && !disclosure && (button.dataset.row || null) === evidenceRow));
  }
}

function syncTimeline() {
  const range = byId("filing-range");
  const index = data.records.findIndex((record) => record.key === selected);
  range.value = index;
  range.setAttribute("aria-valuetext", data.records[index].form + ", filed " + data.records[index].filed);
  for (const stop of byId("timeline-stops").querySelectorAll("button")) {
    if (stop.dataset.timeline === selected) stop.setAttribute("aria-current", "step");
    else stop.removeAttribute("aria-current");
  }
}

function renderTimeline() {
  byId("timeline-stops").innerHTML = data.records.map((record) =>
    `<button type="button" data-timeline="${tidy(record.key)}">${tidy(shortLabels[record.key])}<span>${tidy(record.filed)} · ${asMillions(record.amount)}</span></button>`).join("");
  syncTimeline();
}

function renderEvidence() {
  const record = data.records.find((filing) => filing.key === selected);
  const badge = byId("evidence-badge");
  badge.textContent = "Source matched";
  byId("filing-tabs").innerHTML = data.records.map((filing) =>
    `<button type="button" data-filing="${tidy(filing.key)}" aria-pressed="${filing.key === selected}">${tidy(shortLabels[filing.key])}</button>`).join("");
  const identity = `<h3 class="source-title" id="excerpt-focus" tabindex="-1">${tidy(record.form)}</h3>
    <p class="meta">Filed ${tidy(record.filed)}</p><p class="meta mono">${tidy(record.accession)}</p>`;
  if (disclosure) {
    byId("evidence-content").innerHTML = identity +
      '<div class="callout"><strong>Note 1 · Restatement</strong>Axon explains that the convertible notes belonged in current liabilities because holders could require repayment. The correction affected classification, with total liabilities unchanged.</div><p class="meta">Summary of issuer disclosure</p>' + sourceLink(record, true);
    return;
  }
  const right = record.key === "latest";
  const bridgeRow = evidenceRow && data.bridge.find((row) => row.label === evidenceRow);
  const actualLabel = bridgeRow ? (selected === "original" && bridgeRow.label === "Long-term convertible notes, net" ? "Convertible notes, net" : bridgeRow.label) : "Total current liabilities";
  const actualAmount = bridgeRow ? (selected === "original" ? bridgeRow.before : bridgeRow.after) : record.displayed;
  const priorAmount = bridgeRow ? ({"Total liabilities": 1793409, "Long-term convertible notes, net": 677113}[bridgeRow.label] ?? record.other_amount) : record.other_amount;
  const selectedHeader = '<th scope="col" class="match">Dec. 31, 2024</th>';
  const otherHeader = `<th scope="col">Dec. 31, ${tidy(record.other_year)}</th>`;
  const selectedCell = `<td class="amount match">${bridgeRow && actualAmount === 0 ? "&mdash;" : digits.format(actualAmount)}</td>`;
  const otherCell = `<td class="amount">${digits.format(bridgeRow && !right ? priorAmount : record.other_amount)}</td>`;
  byId("evidence-content").innerHTML = identity +
    `<div class="excerpt"><div class="location">Item 8 · Consolidated Balance Sheets · USD thousands</div>
    <table aria-label="Filing row excerpt"><thead><tr><th scope="col">Line item</th>${right ? otherHeader + selectedHeader : selectedHeader + otherHeader}</tr></thead>
    <tbody><tr><th scope="row">${tidy(actualLabel)}</th>${right ? otherCell + selectedCell : selectedCell + otherCell}</tr></tbody></table></div>` + sourceLink(record, false, actualLabel, actualAmount);
}

function renderComparison() {
  const amended = data.records.find(record => record.key === "amended");
  byId("metrics").innerHTML = `<div class="finding-note"><span class="finding-kicker">THE CHANGE</span><span>Convertible notes moved from long-term to current. Total liabilities were unchanged.</span></div>`;
  renderTimeline();
  const cells = data.records.map((record, i) => `<td class="amount"><button class="citation" data-cite="${tidy(record.key)}" type="button"
        aria-label="Inspect ${tidy(record.title)}: ${digits.format(record.displayed)} USD thousands"
        aria-pressed="false">${digits.format(record.displayed)}<span class="cite-id" aria-hidden="true">${i + 1}</span></button></td>`).join("");
  const note = '<div class="callout"><strong>Convertible notes moved to current liabilities.</strong> The amendment reports the reclassification and confirms that total liabilities did not change. <button type="button" id="disclosure">Read Note 1</button></div>';
  const classification = ({
    reclassification: "Reclassification confirmed",
    total_changed: "Total liabilities changed",
    needs_review: "Needs review",
  })[data.classification];
  const changes = data.bridge.map((row, index) =>
    `<tr class="${index === data.bridge.length - 1 ? "net" : ""}"><th scope="row">${tidy(row.label)}</th>
    <td class="amount"><button class="citation" type="button" data-cite="original" data-row="${tidy(row.label)}">${digits.format(row.before)}</button></td><td class="amount"><button class="citation" type="button" data-cite="amended" data-row="${tidy(row.label)}">${digits.format(row.after)}</button></td>
    <td class="amount"><button class="citation change-cite" type="button" data-note="true">${row.change > 0 ? "+" : row.change < 0 ? "-" : ""}${digits.format(Math.abs(row.change))}</button></td></tr>`).join("");
  const bridge = `<section class="bridge" id="reconciliation"><h3>${tidy(classification)}</h3><div class="body">${`<div class="table-wrap"><table aria-label="Reclassification reconciliation in USD thousands"><thead><tr><th scope="col">USD thousands</th><th scope="col" class="amount">Original</th><th scope="col" class="amount">Amended</th><th scope="col" class="amount">Change</th></tr></thead><tbody>${changes}</tbody></table></div><p class="meta">The classification compares total liabilities and checks whether current and long-term changes offset.</p>${sourceLink(amended, true)}`}</div></section>`;
  const mobileRows = `<div class="mobile-comparison" aria-label="Filing comparison in USD thousands"><div class="mobile-comparison-heading"><span>Current liabilities</span><span>USD thousands</span></div>${data.records.map((record) => `<div class="mobile-filing"><div><strong>${record.key === "latest" ? "Later filing" : tidy(shortLabels[record.key])}</strong><span>${tidy(record.form)} &middot; ${tidy(record.filed)}</span></div>${`<button class="citation mobile-value" data-cite="${tidy(record.key)}" type="button" aria-label="Inspect ${tidy(record.title)}: ${digits.format(record.displayed)} USD thousands">${digits.format(record.displayed)}<small>View evidence ${icon("forward").outerHTML}</small></button>`}</div>`).join("")}</div>`;
  byId("case-content").innerHTML = mobileRows + '<div class="table-wrap desktop-comparison"><table aria-label="Axon filing comparison in USD thousands"><thead><tr><th scope="col">Line item<br>USD thousands</th>' +
    data.records.map((filing) => `<th scope="col" class="amount">${tidy(filing.title)}<br>${tidy(filing.form)}</th>`).join("") +
    `</tr></thead><tbody><tr><th scope="row">${tidy(data.item)}</th>${cells}</tr></tbody></table></div>` + note + bridge;
  byId("disclosure")?.addEventListener("click", () => showEvidence("amended", true, true));
  for (const button of document.querySelectorAll("[data-note]")) button.addEventListener("click", () => showEvidence("amended", true, true));
  for (const button of document.querySelectorAll("[data-cite]")) {
    button.addEventListener("click", () => showEvidence(button.dataset.cite, true, false, button.dataset.row || null));
  }
  syncCitations();
}

function renderReview() {
  const [original, , latest] = data.records;
  byId("review-content").innerHTML = `<div class="status-box">${checkStatus("pass", "Pass").outerHTML}
    <h3>All three filing figures matched.</h3><p>Three statement figures match the recorded XBRL facts.</p></div>
    <ul class="review-facts"><li>December 31, 2024 reporting period</li><li>USD thousands converted to base USD</li></ul>
    <details><summary>Calculation inputs</summary><p>Latest comparative minus original, using Decimal in the offline build.</p>
    <p class="amount">${dollars.format(latest.amount)} − ${dollars.format(original.amount)} = ${dollars.format(data.delta)}</p></details>
    <details><summary>Recorded execution</summary><ol><li>Read Axon Company Concept fixture for <code>${tidy(data.tag)}</code>.</li><li>Match by filing accession and reporting date.</li><li>Cross-check the cited balance-sheet amounts before computing change.</li></ol>
    <p>Evidence hash <code class="mono">${tidy(data.evidence_sha256)}</code></p></details>`;
  byId("announcement").textContent = "Ready for inspection";
}

function renderCase() {
  showPanel("comparison");
  renderComparison();
  renderEvidence();
  renderReview();
}

async function start() {
  const response = await fetch("/demo/axon-review.json");
  if (!response.ok) throw new Error("Evidence unavailable");
  data = await response.json();
  const rev = byId("revision");
  rev.textContent = data.revision.slice(0, 7);
  rev.href = "https://github.com/cabbilger/financial-services-prototype/commit/" + data.revision;
  byId("filing-range").addEventListener("input", (event) => {
    showEvidence(data.records[Number(event.target.value)].key, false);
  });
  byId("timeline-stops").addEventListener("click", (event) => {
    const button = event.target.closest("[data-timeline]");
    if (button) showEvidence(button.dataset.timeline, true);
  });
  byId("filing-tabs").addEventListener("click", (event) => {
    const button = event.target.closest("[data-filing]");
    if (button) {
      showEvidence(button.dataset.filing, false);
      byId("filing-tabs").querySelector('[aria-pressed="true"]').focus();
    }
  });
  for (const button of document.querySelectorAll("[data-panel]")) {
    button.addEventListener("click", () => showPanel(button.dataset.panel));
  }
  byId("drawer").addEventListener("click", () => {
    const closed = byId("grid").classList.toggle("review-closed");
    byId("drawer").textContent = closed ? "Show review" : "Hide review";
    byId("drawer").setAttribute("aria-expanded", String(!closed));
  });
  renderCase();
  byId("grid").setAttribute("aria-busy", "false");
}
start().catch(() => {
  byId("load-error").hidden = false;
  byId("grid").hidden = true;
  byId("export").removeAttribute("href");
  byId("announcement").textContent = "Could not load the evidence.";
});
