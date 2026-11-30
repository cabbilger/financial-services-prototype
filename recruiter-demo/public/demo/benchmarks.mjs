import { icon, status } from "./icons.mjs";
import { benchmarkCases, evaluate, filingLink } from "./reconciliation.mjs";

const find = selector => document.querySelector(selector);
const format = new Intl.NumberFormat("en-US");

function element(tag, copy, className) {
  const node = document.createElement(tag);
  node.textContent = copy;
  if (className) node.className = className;
  return node;
}

function metric(label, amount) {
  const card = element("div", "", "metric");
  card.append(element("p", label), element("strong", format.format(amount)));
  return card;
}

async function load() {
  const response = await fetch("/demo/axon-review.json");
  if (!response.ok) throw new Error("Axon evidence unavailable");
  const cases = benchmarkCases(await response.json());
  const benchmarkResponse = await fetch("/demo/benchmark-evidence.json");
  if (!benchmarkResponse.ok) throw new Error("Benchmark evidence unavailable");
  const pinned = await benchmarkResponse.json();
  const breadth = [
    ["salesforce-period", "Salesforce - wrong fiscal year", "Salesforce - total revenues", "Total revenues", 34857, 37895, "2024-01-31", "2025-01-31", "USD millions", "https://www.sec.gov/Archives/edgar/data/1108524/000110852425000006/crm-20250131.htm", "2025 Form 10-K - revenues - fiscal year ended January 31, 2025", "Total revenues"],
    ["jpmorgan-period", "JPMorgan - wrong year", "JPMorgan Chase - net interest income", "Net interest income", 89267, 92583, "2023-12-31", "2024-12-31", "USD millions", "https://www.sec.gov/Archives/edgar/data/19617/000001961725000270/R55.htm", "2024 Form 10-K - interest income and expense - year ended December 31, 2024", "Net interest income"],
    ["tsmc-currency", "TSMC - currency column", "TSMC - net revenue", "Net revenue", 88268, 2894308, "2024-12-31", "2024-12-31", "NT$ millions", "https://www.sec.gov/Archives/edgar/data/1046179/000119312525083423/d896993d20f.htm", "2024 Form 20-F - operating results - year ended December 31, 2024 - NT$ column", "Net revenue"]
  ];
  for (const [id,name,company,metric,candidate,amount,candidatePeriod,period,unit,source,sourceLabel,evidenceLabel] of breadth) {
    const evidence = pinned[id];
    if (!evidence || evidence.amount !== amount || evidence.candidate !== candidate || evidence.period !== period || evidence.unit !== unit || evidence.source !== source) throw new Error("Benchmark fixture mismatch: " + id);
    cases.push({id,name,evidenceLabel,target:{company,metric,amount:evidence.amount,period:evidence.period,source:evidence.source,sourceLabel,unit:evidence.unit},claim:{metric,amount:evidence.candidate,period:candidatePeriod,source:evidence.source},diagnosis:id==='tsmc-currency'?'Currency selection: the candidate uses the US-dollar convenience amount for an NT-dollar request.':'Period selection: the candidate uses the previous year for the requested period.',trace:[["Evidence",sourceLabel],["Candidate",String(candidate)+(id==='tsmc-currency'?' US$ millions':' '+unit)],["Expected",String(amount)+' '+unit]]});
  }
  const results = cases.map(testCase => ({
    ...testCase,
    checks: evaluate(testCase),
  })).map(result => ({ ...result, pass: result.checks.every(check => check.pass) }));
  const rejected = results.filter(result => !result.pass).length;
  find("#case-summary").textContent = `${results.length} fixtures · ${results.length - rejected} accepted · ${rejected} rejected`;

  for (const result of results) {
    const item = element("li", "");
    const link = element("a", result.name);
    link.href = `#${result.id}`;
    link.append(status(result.pass ? "pass" : "fail", result.pass ? "Pass" : "Fail"));
    item.append(link);
    find("#cases").append(item);
  }

  function showCase() {
    const result = results.find(item => `#${item.id}` === location.hash) ?? results[0];
    for (const link of document.querySelectorAll("#cases a")) {
      if (link.hash === `#${result.id}`) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
    find("#case-company").textContent = result.target.company;
    find("#case-title").textContent = result.name;
    find("#case-verdict").textContent = result.pass ? "Accepted" : "Rejected";
    find("#case-verdict").classList.toggle("warn", !result.pass);
    find("#case-metrics").replaceChildren(
      metric("Candidate · USD thousands", result.claim.amount),
      metric("Verified · USD thousands", result.target.amount),
    );
    find("#diagnosis").textContent = result.diagnosis;
    find("#checks").replaceChildren(...result.checks.map(check => {
      const item = element("li", "");
      item.append(element("span", check.label), status(check.pass ? "pass" : "fail", check.pass ? "Pass" : "Fail"));
      if (!check.pass && check.label !== "Source document") {
        const display = value => typeof value === "number" ? format.format(value) : value;
        item.append(element("small", `Candidate ${display(check.candidate)} · Expected ${display(check.expected)}`));
      }
      return item;
    }));
    find("#trace").replaceChildren(...result.trace.map(([step, details]) => {
      const item = element("li", "");
      item.append(element("strong", step), element("p", details));
      return item;
    }));
    find("#evidence-location").textContent = result.target.sourceLabel;
    find("#case-evidence").href = filingLink(result.target.source, result.evidenceLabel);
    const candidateReference = find("#candidate-reference");
    candidateReference.replaceChildren();
    if (result.claim.source !== result.target.source) {
      const reference = element("a", "Open candidate filing ", "source-link");
      reference.append(icon("arrow"));
      reference.href = filingLink(result.claim.source, result.evidenceLabel);
      reference.target = "_blank";
      reference.rel = "noopener noreferrer";
      candidateReference.append(reference);
    }
  }

  window.addEventListener("hashchange", showCase);
  showCase();
  find("#benchmark-content").hidden = false;
}

load().catch(() => { find("#load-error").hidden = false; });
