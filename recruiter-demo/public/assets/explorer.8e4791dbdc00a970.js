var p=`<!-- @license lucide-static v1.77.0 - ISC -->
<svg
  class="lucide lucide-arrow-right"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="M5 12h14" />
  <path d="m12 5 7 7-7 7" />
</svg>
`;var w=`<!-- @license lucide-static v1.77.0 - ISC -->
<svg
  class="lucide lucide-arrow-up-right"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="M7 7h10v10" />
  <path d="M7 17 17 7" />
</svg>
`;var v=`<!-- @license lucide-static v1.77.0 - ISC -->
<svg
  class="lucide lucide-circle-check"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <circle cx="12" cy="12" r="10" />
  <path d="m16 9-5.5 5.5L8 12" />
</svg>
`;var f=`<!-- @license lucide-static v1.77.0 - ISC -->
<svg
  class="lucide lucide-triangle-alert"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" />
  <path d="M12 9v4" />
  <path d="M12 17h.01" />
</svg>
`;var g=`<!-- @license lucide-static v1.77.0 - ISC -->
<svg
  class="lucide lucide-octagon-x"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="m15 9-6 6" />
  <path d="M2.586 16.726A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2h6.624a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586z" />
  <path d="m9 9 6 6" />
</svg>
`;var M={arrow:w,forward:p,pass:v,review:f,fail:g};function k(o){let r=M[o].replace("<svg",'<svg aria-hidden="true" focusable="false"').replace(/(width|height)="24"/g,'$1="16"'),e=new DOMParser().parseFromString(r,"image/svg+xml").documentElement;return document.importNode(e,!0)}var t=o=>document.getElementById(o),d=new Intl.NumberFormat("en-US");function u(o,r){let e=document.createElement("a");return e.textContent=o,e.href=r,e.target="_blank",e.rel="noopener noreferrer",e}function x(o,r,e){t(o).replaceChildren(...r.map(i=>{let c=document.createElement("li");return c.append(e(i)),c}))}function C(o){let r=t("company").value,{entity:e,filings:i,detail:c}=o.cases[r],{history_size:y,entity_name:_,cik:b}=i.value,m=i.value.filings.filter(n=>t("amendments").checked||!n.is_amendment);t("status").textContent=`${_} \xB7 CIK ${b} \xB7 ${d.format(m.length)} annual filings shown from ${d.format(y)} filings reviewed`,t("company-source").href=e.provenance[0].url,t("history").replaceChildren(...m.map(n=>{let a=document.createElement("tr");for(let l of[n.form,n.filing_date,n.report_date,n.accession])a.insertCell().textContent=l??"\u2014";let h=a.insertCell();if(n.primary_document_url){let l=u("Open filing ",n.primary_document_url);l.append(k("arrow")),h.append(l)}else h.textContent="Unavailable";return a})),x("history-sources",i.provenance,({url:n})=>u(n.split("/").at(-1),n));let s=c.value;t("archive-meta").textContent=`${s.form} \xB7 Filed ${s.filing_date} \xB7 ${s.accession}`,t("primary").href=s.primary_document_url,t("index").href=s.index_url,t("document-count").textContent=`Archive documents (${d.format(s.documents.length)})`,x("documents",s.documents,({name:n,url:a})=>u(n,a)),t("raw").textContent=JSON.stringify(c,null,2)}async function B(){let o=await fetch("/demo/replay.json");if(!o.ok)throw new Error("Replay data unavailable");let r=await o.json(),e=t("revision");e.textContent=r.revision.slice(0,7),e.href=`https://github.com/cabbilger/financial-services-prototype/commit/${r.revision}`;for(let i of["company","amendments"])t(i).addEventListener("change",()=>C(r));C(r)}B().catch(()=>{t("status").textContent="The recorded replay could not load. Reload to try again."});
