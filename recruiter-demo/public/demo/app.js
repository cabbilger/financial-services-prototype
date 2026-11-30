import { icon } from "./icons.mjs";
"use strict";

const byId = (id) => document.getElementById(id);
const number = new Intl.NumberFormat("en-US");

function link(label, url) {
  const anchor = document.createElement("a");
  anchor.textContent = label;
  anchor.href = url;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
  return anchor;
}

function renderList(id, items, renderItem) {
  byId(id).replaceChildren(...items.map((item) => {
    const row = document.createElement("li");
    row.append(renderItem(item));
    return row;
  }));
}

function renderCase(replay) {
  const ticker = byId("company").value;
  const { entity, filings, detail } = replay.cases[ticker];
  const { history_size, entity_name, cik } = filings.value;
  const rows = filings.value.filings.filter((filing) =>
    byId("amendments").checked || !filing.is_amendment);
  byId("status").textContent = `${entity_name} · CIK ${cik} · ${number.format(rows.length)} annual filings shown from ${number.format(history_size)} filings reviewed`;
  byId("company-source").href = entity.provenance[0].url;
  byId("history").replaceChildren(...rows.map((filing) => {
    const row = document.createElement("tr");
    for (const field of [filing.form, filing.filing_date, filing.report_date, filing.accession]) {
      row.insertCell().textContent = field ?? "—";
    }
    const documentCell = row.insertCell();
    if (filing.primary_document_url) {
      const filingLink = link("Open filing ", filing.primary_document_url);
      filingLink.append(icon("arrow"));
      documentCell.append(filingLink);
    } else {
      documentCell.textContent = "Unavailable";
    }
    return row;
  }));
  renderList("history-sources", filings.provenance, ({ url }) => link(url.split("/").at(-1), url));
  const archive = detail.value;
  byId("archive-meta").textContent = `${archive.form} · Filed ${archive.filing_date} · ${archive.accession}`;
  byId("primary").href = archive.primary_document_url;
  byId("index").href = archive.index_url;
  byId("document-count").textContent = `Archive documents (${number.format(archive.documents.length)})`;
  renderList("documents", archive.documents, ({ name, url }) => link(name, url));
  byId("raw").textContent = JSON.stringify(detail, null, 2);
}

async function start() {
  const response = await fetch("/demo/replay.json");
  if (!response.ok) throw new Error("Replay data unavailable");
  const replay = await response.json();
  const revision = byId("revision");
  revision.textContent = replay.revision.slice(0, 7);
  revision.href = `https://github.com/cabbilger/financial-services-prototype/commit/${replay.revision}`;
  for (const id of ["company", "amendments"]) {
    byId(id).addEventListener("change", () => renderCase(replay));
  }
  renderCase(replay);
}

start().catch(() => {
  byId("status").textContent = "The recorded replay could not load. Reload to try again.";
});
