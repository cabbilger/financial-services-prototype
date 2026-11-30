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
`;var h=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var f=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var w=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var M={arrow:h,forward:p,pass:f,review:w,fail:g};function j(n){let e=M[n].replace("<svg",'<svg aria-hidden="true" focusable="false"').replace(/(width|height)="24"/g,'$1="16"'),o=new DOMParser().parseFromString(e,"image/svg+xml").documentElement;return document.importNode(o,!0)}function E(n,e){let o=document.createElement("span");return o.className="wb-status wb-status-"+n,o.append(j(n),e),o}function m(n,e){document.querySelector('[data-check="'+n+'"]').prepend(E(e?"pass":"fail",e?"Pass":"Fail")," ")}var s=n=>document.querySelector(n),l=new Intl.NumberFormat("en-US"),v={basic:"Operating cash flow less cash purchases of property and equipment, net of proceeds and incentives.",repayments:"Free cash flow less principal repayments of finance leases and financing obligations.",equipment:"Free cash flow less equipment acquired under finance leases, other finance lease principal repayments, and financing obligations."};function a(n,e,o){let r=document.createElement(n);return r.textContent=e,o&&(r.className=o),r}async function I(){let n=await fetch("/demo/amazon-review.json");if(!n.ok)throw new Error("Evidence unavailable");let e=await n.json(),o=[],r=e.measures.find(t=>t.id===e.requested_measure_id),{operating_cash_flow:k,cash_capex:x,lease_principal:b,financing_principal:C}=e.inputs;m("definition",r?.id==="repayments"&&r.label===v.repayments.slice(0,-1)),m("arithmetic",k+x+b+C===r?.amount);function u(t,i=!1){for(let[d,c]of o)c.setAttribute("aria-pressed",String(d===t.id));s("#source-cell").replaceChildren(a("dt",t.label),a("dd",`$${l.format(t.amount)} million`,"amount"),a("dd","Year ended December 31, 2024 \xB7 annual column","meta")),s("#source-definition").textContent=v[t.id],s("#source-link").href=e.source_url+"#:~:text="+encodeURIComponent(t.label),i&&s("#source-panel").focus()}s("#source-location").textContent=e.location,s("#source-accession").textContent=e.accession;for(let t of e.measures){let i=a("button","","measure-row");i.type="button",i.append(a("span",t.label),a("strong",`$${l.format(t.amount)}M`)),i.addEventListener("click",()=>u(t,!0)),o.push([t.id,i]),s("#measures").append(i)}s("#check-answer").addEventListener("click",()=>{let t=e.measures.find(c=>c.id===e.requested_measure_id),i=e.measures.find(c=>c.id===e.candidate.measure_id),d=s("#verdict");d.hidden=!1,d.textContent=`Definition mismatch: $${l.format(i.amount)} million is ${i.label}. The requested measure is $${l.format(t.amount)} million; the candidate overstates it by $${l.format(i.amount-t.amount)} million.`,u(t,!0)}),u(e.measures.find(t=>t.id===e.requested_measure_id)),s("#review").hidden=!1}I().catch(()=>{s("#load-error").hidden=!1});
