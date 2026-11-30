var C=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var y=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var T=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var E=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var L=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var G={arrow:y,forward:C,pass:T,review:E,fail:L};function x(n){let a=G[n].replace("<svg",'<svg aria-hidden="true" focusable="false"').replace(/(width|height)="24"/g,'$1="16"'),r=new DOMParser().parseFromString(a,"image/svg+xml").documentElement;return document.importNode(r,!0)}function S(n,a){let r=document.createElement("span");return r.className="wb-status wb-status-"+n,r.append(x(n),a),r}var J="https://www.sec.gov/Archives/edgar/data",$=`${J}/1590976/000159097624000070/exhibit991-4q2024earningre.htm`,j="2024-06-30",K=82237,O=[{label:"Net (loss) income",value:-56443},{label:"(Benefit) provision for income taxes",value:-1342},{label:"Interest (income) expense",value:1842},{label:"Depreciation",value:26178},{label:"Amortization",value:6811},{label:"Goodwill and other intangible asset impairment",value:88389,note:"1"},{label:"Abandonment of construction in process",value:8735,note:"2"},{label:"Litigation settlement",value:0,note:"3"},{label:"Professional fees",value:3096,note:"4"},{label:"Stock-based compensation expense",value:4935,note:"5"},{label:"Adjustments to tax receivable agreement liability",value:36,note:"6"}];function A(n,a){return`${n}#:~:text=${encodeURIComponent(a).replaceAll("-","%2D")}`}function I(n){if(!n.every(Number.isSafeInteger))throw new TypeError("Expected whole USD thousands");let a=n.reduce((r,c)=>r+c,0);if(!Number.isSafeInteger(a))throw new RangeError("Reconciliation exceeds safe integer range");return a}function D(n){let[a,r,c]=n.records,w="Axon \xB7 FY2024 current liabilities",p=r.displayed,i={company:w,metric:"Total current liabilities",amount:p,period:n.period,source:r.url,sourceLabel:"2024 Form 10-K/A \xB7 Item 8, Consolidated Balance Sheets, Dec. 31, 2024 column",trace:[["Evidence","Select the FY2024 reporting date and the amended filing occurrence."],["Computation",`Amended ${p.toLocaleString("en-US")} minus original ${a.displayed.toLocaleString("en-US")} = ${(p-a.displayed).toLocaleString("en-US")} (USD thousands).`],["Cross-check",`The later filing repeats ${c.displayed.toLocaleString("en-US")} in its FY2024 comparative column.`]]},g=O.map(o=>o.value),e=g.map((o,l)=>l===1?-o:o),h=g.filter((o,l)=>l!==5),t={company:"Malibu Boats \xB7 FY2024 adjusted EBITDA",metric:"Adjusted EBITDA",amount:K,period:j,source:$,sourceLabel:"Exhibit 99.1 \xB7 page 10, Fiscal Year Ended June 30, 2024 column"};function d(o,l,v,b,f){return{id:o,name:l,target:t,evidenceLabel:f,claim:{amount:I(v),period:j,source:$,metric:"Adjusted EBITDA"},diagnosis:b,trace:[["Evidence","Use the FY2024 annual column in the issuer\u2019s reconciliation on page 10."],["Computation",`Candidate inputs: ${v.join(" + ")} (USD thousands).`],["Cross-check",`Verified signed bridge: ${g.join(" + ")} = ${I(g).toLocaleString("en-US")}.`]]}}return[{id:"axon-control",name:"Amended filing selected",target:i,evidenceLabel:i.metric,claim:{amount:p,period:n.period,source:r.url,metric:i.metric},diagnosis:"The selected balance-sheet cell agrees with the amended filing and the later comparative.",trace:i.trace},{id:"axon-stale",name:"Original filing presented as amended",target:i,evidenceLabel:i.metric,claim:{amount:a.displayed,period:n.period,source:a.url,metric:i.metric},diagnosis:"Filing selection. The claim uses the valid original figure but the review calls for the amendment.",trace:i.trace},{id:"axon-period",name:"Later-year column substituted",target:i,evidenceLabel:i.metric,claim:{amount:c.other_amount,period:`${c.other_year}-12-31`,source:c.url,metric:i.metric},diagnosis:"Period selection. The candidate reads the current-year column of the later filing for an FY2024 review.",trace:i.trace},d("malibu-control","Signed EBITDA bridge ties",g,"The signed sum ties exactly to the issuer\u2019s reported non-GAAP total.","Reconciliation of Net (Loss) Income to Non-GAAP Adjusted EBITDA"),d("malibu-sign","Tax benefit treated as an expense",e,"Sign handling. The candidate adds a positive tax expense where the issuer reports a negative tax benefit.","(Benefit) provision for income taxes"),d("malibu-omission","Impairment add-back omitted",h,"Adjustment coverage. The candidate omits the issuer\u2019s impairment add-back. Footnote 1 identifies the charge.","Reconciliation of Net (Loss) Income to Non-GAAP Adjusted EBITDA")]}function F({claim:n,target:a}){return[{label:"Metric",candidate:n.metric,expected:a.metric},{label:"Reporting period",candidate:n.period,expected:a.period},{label:"Source document",candidate:n.source,expected:a.source},{label:`Exact amount - ${a.unit||"USD thousands"}`,candidate:n.amount,expected:a.amount}].map(r=>({...r,pass:r.candidate===r.expected}))}var s=n=>document.querySelector(n),B=new Intl.NumberFormat("en-US");function m(n,a,r){let c=document.createElement(n);return c.textContent=a,r&&(c.className=r),c}function U(n,a){let r=m("div","","metric");return r.append(m("p",n),m("strong",B.format(a))),r}async function V(){let n=await fetch("/demo/axon-review.json");if(!n.ok)throw new Error("Axon evidence unavailable");let a=D(await n.json()),r=await fetch("/demo/benchmark-evidence.json");if(!r.ok)throw new Error("Benchmark evidence unavailable");let c=await r.json(),w=[["salesforce-period","Salesforce - wrong fiscal year","Salesforce - total revenues","Total revenues",34857,37895,"2024-01-31","2025-01-31","USD millions","https://www.sec.gov/Archives/edgar/data/1108524/000110852425000006/crm-20250131.htm","2025 Form 10-K - revenues - fiscal year ended January 31, 2025","Total revenues"],["jpmorgan-period","JPMorgan - wrong year","JPMorgan Chase - net interest income","Net interest income",89267,92583,"2023-12-31","2024-12-31","USD millions","https://www.sec.gov/Archives/edgar/data/19617/000001961725000270/R55.htm","2024 Form 10-K - interest income and expense - year ended December 31, 2024","Net interest income"],["tsmc-currency","TSMC - currency column","TSMC - net revenue","Net revenue",88268,2894308,"2024-12-31","2024-12-31","NT$ millions","https://www.sec.gov/Archives/edgar/data/1046179/000119312525083423/d896993d20f.htm","2024 Form 20-F - operating results - year ended December 31, 2024 - NT$ column","Net revenue"]];for(let[e,h,t,d,o,l,v,b,f,N,k,M]of w){let u=c[e];if(!u||u.amount!==l||u.candidate!==o||u.period!==b||u.unit!==f||u.source!==N)throw new Error("Benchmark fixture mismatch: "+e);a.push({id:e,name:h,evidenceLabel:M,target:{company:t,metric:d,amount:u.amount,period:u.period,source:u.source,sourceLabel:k,unit:u.unit},claim:{metric:d,amount:u.candidate,period:v,source:u.source},diagnosis:e==="tsmc-currency"?"Currency selection: the candidate uses the US-dollar convenience amount for an NT-dollar request.":"Period selection: the candidate uses the previous year for the requested period.",trace:[["Evidence",k],["Candidate",String(o)+(e==="tsmc-currency"?" US$ millions":" "+f)],["Expected",String(l)+" "+f]]})}let p=a.map(e=>({...e,checks:F(e)})).map(e=>({...e,pass:e.checks.every(h=>h.pass)})),i=p.filter(e=>!e.pass).length;s("#case-summary").textContent=`${p.length} fixtures \xB7 ${p.length-i} accepted \xB7 ${i} rejected`;for(let e of p){let h=m("li",""),t=m("a",e.name);t.href=`#${e.id}`,t.append(S(e.pass?"pass":"fail",e.pass?"Pass":"Fail")),h.append(t),s("#cases").append(h)}function g(){let e=p.find(t=>`#${t.id}`===location.hash)??p[0];for(let t of document.querySelectorAll("#cases a"))t.hash===`#${e.id}`?t.setAttribute("aria-current","true"):t.removeAttribute("aria-current");s("#case-company").textContent=e.target.company,s("#case-title").textContent=e.name,s("#case-verdict").textContent=e.pass?"Accepted":"Rejected",s("#case-verdict").classList.toggle("warn",!e.pass),s("#case-metrics").replaceChildren(U("Candidate \xB7 USD thousands",e.claim.amount),U("Verified \xB7 USD thousands",e.target.amount)),s("#diagnosis").textContent=e.diagnosis,s("#checks").replaceChildren(...e.checks.map(t=>{let d=m("li","");if(d.append(m("span",t.label),S(t.pass?"pass":"fail",t.pass?"Pass":"Fail")),!t.pass&&t.label!=="Source document"){let o=l=>typeof l=="number"?B.format(l):l;d.append(m("small",`Candidate ${o(t.candidate)} \xB7 Expected ${o(t.expected)}`))}return d})),s("#trace").replaceChildren(...e.trace.map(([t,d])=>{let o=m("li","");return o.append(m("strong",t),m("p",d)),o})),s("#evidence-location").textContent=e.target.sourceLabel,s("#case-evidence").href=A(e.target.source,e.evidenceLabel);let h=s("#candidate-reference");if(h.replaceChildren(),e.claim.source!==e.target.source){let t=m("a","Open candidate filing ","source-link");t.append(x("arrow")),t.href=A(e.claim.source,e.evidenceLabel),t.target="_blank",t.rel="noopener noreferrer",h.append(t)}}window.addEventListener("hashchange",g),g(),s("#benchmark-content").hidden=!1}V().catch(()=>{s("#load-error").hidden=!1});
