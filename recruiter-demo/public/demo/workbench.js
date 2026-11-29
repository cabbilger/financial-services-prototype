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
let guideStep = -1;
const walkthrough = [
  { title: "Start with the original filing", copy: "The original 10-K reported the December 2024 balance. The evidence pane highlights that exact column.", key: "original" },
  { title: "Find the filing that changed the number", copy: "The 10-K/A increased current liabilities for the same reporting date. The later comparative retained the amended figure.", key: "amended" },
  { title: "Reconcile both sides of the move", copy: "Note 1 shows the debt moving from long-term to current. The offset and the unchanged total are checked below.", key: "amended", bridge: true },
  { title: "Catch a plausible wrong answer", copy: "This test uses the right filing but the 2025 column. The requested balance is the December 2024 comparative.", key: "latest", mode: "eval" },
];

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

function renderTimeline(scenario) {
  byId("timeline-stops").innerHTML = data.records.map((record) =>
    `<button type="button" data-timeline="${tidy(record.key)}">${tidy(shortLabels[record.key])}<span>${tidy(record.filed)} · ${scenario === "missing" && record.key === "amended" ? "Unavailable" : asMillions(record.amount)}</span></button>`).join("");
  syncTimeline();
}

function renderEvidence() {
  const missing = byId("scenario").value === "missing" && selected === "amended";
  const record = data.records.find((filing) => filing.key === selected);
  const badge = byId("evidence-badge");
  badge.textContent = missing ? "Evidence missing" : "Source matched";
  badge.classList.toggle("warn", missing);
  byId("filing-tabs").innerHTML = data.records.map((filing) =>
    `<button type="button" data-filing="${tidy(filing.key)}" aria-pressed="${filing.key === selected}">${tidy(shortLabels[filing.key])}</button>`).join("");
  const identity = `<h3 class="source-title" id="excerpt-focus" tabindex="-1">${tidy(record.form)}</h3>
    <p class="meta">Filed ${tidy(record.filed)}</p><p class="meta mono">${tidy(record.accession)}</p>`;
  if (missing) {
    byId("evidence-content").innerHTML = identity +
      '<div class="callout warn"><strong>Amendment excerpt unavailable</strong>This test case withholds the amendment evidence. Review is blocked until the filing row can be verified.</div>';
    return;
  }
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

function renderComparison(scenario) {
  const missing = scenario === "missing";
  const wrongPeriod = scenario === "eval";
  const [original, amended, latest] = data.records;
  byId("metrics").innerHTML = `<div class="finding-note"><span class="finding-kicker">THE CHANGE</span><span>Convertible notes moved from long-term to current. Total liabilities were unchanged.</span></div>`;
  renderTimeline(scenario);
  const cells = data.records.map((record, i) => missing && record.key === amended.key
    ? '<td class="amount"><span class="pill warn">Unavailable</span></td>'
    : `<td class="amount"><button class="citation" data-cite="${tidy(record.key)}" type="button"
        aria-label="Inspect ${tidy(record.title)}: ${digits.format(record.displayed)} USD thousands"
        aria-pressed="false">${digits.format(record.displayed)}<span class="cite-id" aria-hidden="true">${i + 1}</span></button></td>`).join("");
  let note = '<div class="callout"><strong>Convertible notes moved to current liabilities.</strong> The amendment reports the reclassification and confirms that total liabilities did not change. <button type="button" id="disclosure">Read Note 1</button></div>';
  if (missing) {
    note = '<div class="callout warn"><strong>Verification blocked</strong>The original and comparative remain visible for inspection. The amendment is needed to verify the reclassification and complete the evidence export.</div>';
  }
  if (wrongPeriod) {
    note = `<div class="callout warn"><strong>Test case · Correct filing, wrong period column</strong>A candidate answer selected ${digits.format(latest.other_amount)} from the 2025 column. The requested 2024 comparative is ${digits.format(latest.displayed)}. <button id="eval-source" type="button">Compare the columns</button></div>`;
  }
  const classification = missing ? "Needs review" : ({
    reclassification: "Reclassification confirmed",
    total_changed: "Total liabilities changed",
    needs_review: "Needs review",
  })[data.classification];
  const changes = missing ? "" : data.bridge.map((row, index) =>
    `<tr class="${index === data.bridge.length - 1 ? "net" : ""}"><th scope="row">${tidy(row.label)}</th>
    <td class="amount"><button class="citation" type="button" data-cite="original" data-row="${tidy(row.label)}">${digits.format(row.before)}</button></td><td class="amount"><button class="citation" type="button" data-cite="amended" data-row="${tidy(row.label)}">${digits.format(row.after)}</button></td>
    <td class="amount"><button class="citation change-cite" type="button" data-note="true">${row.change > 0 ? "+" : row.change < 0 ? "-" : ""}${digits.format(Math.abs(row.change))}</button></td></tr>`).join("");
  const bridge = `<section class="bridge" id="reconciliation"><h3>${tidy(classification)}</h3><div class="body">${missing
    ? '<p class="meta">The amendment evidence is unavailable in this test. Classification is withheld.</p>'
    : `<div class="table-wrap"><table aria-label="Reclassification reconciliation in USD thousands"><thead><tr><th scope="col">USD thousands</th><th scope="col" class="amount">Original</th><th scope="col" class="amount">Amended</th><th scope="col" class="amount">Change</th></tr></thead><tbody>${changes}</tbody></table></div><p class="meta">The classification compares total liabilities and checks whether current and long-term changes offset.</p>${sourceLink(amended, true)}`}</div></section>`;
  const mobileRows = `<div class="mobile-comparison" aria-label="Filing comparison in USD thousands"><div class="mobile-comparison-heading"><span>Current liabilities</span><span>USD thousands</span></div>${data.records.map((record) => `<div class="mobile-filing"><div><strong>${record.key === "latest" ? "Later filing" : tidy(shortLabels[record.key])}</strong><span>${tidy(record.form)} &middot; ${tidy(record.filed)}</span></div>${missing && record.key === "amended" ? '<span class="pill warn">Unavailable</span>' : `<button class="citation mobile-value" data-cite="${tidy(record.key)}" type="button" aria-label="Inspect ${tidy(record.title)}: ${digits.format(record.displayed)} USD thousands">${digits.format(record.displayed)}<small>View evidence &rarr;</small></button>`}</div>`).join("")}</div>`;
  byId("case-content").innerHTML = mobileRows + '<div class="table-wrap desktop-comparison"><table aria-label="Axon filing comparison in USD thousands"><thead><tr><th scope="col">Line item<br>USD thousands</th>' +
    data.records.map((filing) => `<th scope="col" class="amount">${tidy(filing.title)}<br>${tidy(filing.form)}</th>`).join("") +
    `</tr></thead><tbody><tr><th scope="row">${tidy(data.item)}</th>${cells}</tr></tbody></table></div>` + note + bridge;
  byId("disclosure")?.addEventListener("click", () => showEvidence("amended", true, true));
  byId("eval-source")?.addEventListener("click", () => showEvidence("latest", true));
  for (const button of document.querySelectorAll("[data-note]")) button.addEventListener("click", () => showEvidence("amended", true, true));
  for (const button of document.querySelectorAll("[data-cite]")) {
    button.addEventListener("click", () => showEvidence(button.dataset.cite, true, false, button.dataset.row || null));
  }
  syncCitations();
}

function renderReview(scenario) {
  const missing = scenario === "missing";
  const wrongPeriod = scenario === "eval";
  const [original, , latest] = data.records;
  const gate = missing ? "Blocked" : wrongPeriod ? "Eval failed" : "Ready for inspection";
  const status = missing ? "Amendment evidence unavailable." : wrongPeriod ? "Candidate answer failed the fiscal-period check." : "Three statement figures match the recorded XBRL facts.";
  byId("review-content").innerHTML = `<div class="status-box"><span class="pill ${missing || wrongPeriod ? "warn" : ""}">${checkStatus(missing ? "review" : wrongPeriod ? "fail" : "pass", gate).outerHTML}</span>
    <h3>${missing ? "Amendment evidence is missing." : wrongPeriod ? "The selected period does not match." : "All three filing figures matched."}</h3><p>${status}</p></div>
    <ul class="review-facts"><li>December 31, 2024 reporting period</li><li>USD thousands converted to base USD</li>${wrongPeriod ? "<li>Candidate used December 31, 2025</li>" : ""}</ul>
    <details><summary>Calculation inputs</summary><p>Latest comparative minus original, using Decimal in the offline build.</p>
    <p class="amount">${dollars.format(latest.amount)} − ${dollars.format(original.amount)} = ${dollars.format(data.delta)}</p></details>
    <details><summary>Recorded execution</summary><ol><li>Read Axon Company Concept fixture for <code>${tidy(data.tag)}</code>.</li><li>Match by filing accession and reporting date.</li><li>Cross-check the cited balance-sheet amounts before computing change.</li></ol>
    <p>Evidence hash <code class="mono">${tidy(data.evidence_sha256)}</code></p></details>`;
  const exportLink = byId("export");
  exportLink.setAttribute("aria-disabled", String(missing));
  exportLink.tabIndex = missing ? -1 : 0;
  if (missing) exportLink.removeAttribute("href");
  else exportLink.href = "/demo/axon-evidence.csv";
  byId("announcement").textContent = gate;
}

function renderCase() {
  const scenario = byId("scenario").value;
  selected = scenario === "eval" ? "latest" : "amended";
  disclosure = false;
  evidenceRow = null;
  showPanel("comparison");
  renderComparison(scenario);
  renderEvidence();
  renderReview(scenario);
}

function showGuide(index) {
  guideStep = index;
  const step = walkthrough[index];
  byId("scenario").value = step.mode ?? "review";
  renderCase();
  showEvidence(step.key, false);
  if (step.bridge) {
    const bridge = byId("reconciliation");
    byId("case-content").prepend(bridge);
    bridge.classList.add("featured");
    bridge.open = true;
  } else if (!step.mode) {
    showPanel("evidence");
  }
  byId("guide").hidden = false;
  byId("guide-count").textContent = `SAMPLE AUDIT · ${index + 1} OF ${walkthrough.length}`;
  byId("guide-title").textContent = step.title;
  byId("guide-copy").textContent = step.copy;
  byId("guide-progress").innerHTML = walkthrough.map((_, i) => i <= index ? '<span class="done"></span>' : "<span></span>").join("");
  byId("guide-back").disabled = index === 0;
  byId("guide-next").textContent = index === walkthrough.length - 1 ? "Finish" : "Next";
  byId("guide-title").focus();
}

function closeGuide(restoreFocus) {
  guideStep = -1;
  byId("guide").hidden = true;
  if (restoreFocus) byId("run-audit").focus();
}

async function start() {
  const response = await fetch("/demo/axon-review.json");
  if (!response.ok) throw new Error("Evidence unavailable");
  data = await response.json();
  const rev = byId("revision");
  rev.textContent = data.revision.slice(0, 7);
  rev.href = "https://github.com/cabbilger/financial-services-prototype/commit/" + data.revision;
  byId("scenario").addEventListener("change", () => {
    closeGuide(false);
    renderCase();
  });
  byId("run-audit").addEventListener("click", () => showGuide(0));
  for (const button of document.querySelectorAll("[data-hero-note]")) button.addEventListener("click", () => showEvidence("amended", true, true));
  byId("guide-back").addEventListener("click", () => showGuide(guideStep - 1));
  byId("guide-next").addEventListener("click", () => {
    if (guideStep === walkthrough.length - 1) {
      byId("scenario").value = "review";
      renderCase();
      closeGuide(true);
    } else showGuide(guideStep + 1);
  });
  byId("guide-exit").addEventListener("click", () => closeGuide(true));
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
  byId("scenario").disabled = true;
  byId("run-audit").disabled = true;
  byId("announcement").textContent = "Could not load the evidence.";
});
