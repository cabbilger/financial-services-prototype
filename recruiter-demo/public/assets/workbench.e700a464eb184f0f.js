var U=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var H=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var I=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var R=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var G={arrow:U,pass:H,review:I,fail:R};function L(t){let e=G[t].replace("<svg",'<svg aria-hidden="true" focusable="false"').replace(/(width|height)="24"/g,'$1="16"'),i=new DOMParser().parseFromString(e,"image/svg+xml").documentElement;return document.importNode(i,!0)}function N(t,e){let i=document.createElement("span");return i.className="wb-status wb-status-"+t,i.append(L(t),e),i}var n=t=>document.getElementById(t),d=new Intl.NumberFormat("en-US"),T=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0}),V=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",minimumFractionDigits:3,maximumFractionDigits:3}),s=t=>String(t).replace(/[&<>"']/g,e=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[e]),K=t=>V.format(Number(t)/1e6)+"M",M={original:"Original",amended:"Amendment",latest:"Comparative"},o,h="amended",x=!1,v=null,b=-1,f=[{title:"Start with the original filing",copy:"The original 10-K reported the December 2024 balance. The evidence pane highlights that exact column.",key:"original"},{title:"Find the filing that changed the number",copy:"The 10-K/A increased current liabilities for the same reporting date. The later comparative retained the amended figure.",key:"amended"},{title:"Reconcile both sides of the move",copy:"Note 1 shows the debt moving from long-term to current. The offset and the unchanged total are checked below.",key:"amended",bridge:!0},{title:"Catch a plausible wrong answer",copy:"This test uses the right filing but the 2025 column. The requested balance is the December 2024 comparative.",key:"latest",mode:"eval"}];function D(t,e=!1,i="Total current liabilities",r=t.displayed){let m=e?"#:~:text=holders%20of%20the%20Notes%20exercised%20this%20put%20option":"#:~:text="+encodeURIComponent(i)+(r===0?"":","+encodeURIComponent(d.format(r)));return'<a class="source-link" target="_blank" rel="noopener noreferrer" href="'+s(t.url+m)+'">'+(e?"Open restatement disclosure":"Open filing at cited text")+" "+L("arrow").outerHTML+"</a>"}function C(t){n("grid").dataset.mobilePanel=t;for(let e of document.querySelectorAll("[data-panel]"))e.setAttribute("aria-pressed",String(e.dataset.panel===t))}function p(t,e,i=!1,r=null){h=t,x=i,v=r,q(),F(),j(),e&&(C("evidence"),n("excerpt-focus")?.focus())}function F(){for(let t of document.querySelectorAll("[data-cite]"))t.setAttribute("aria-pressed",String(t.dataset.cite===h&&!x&&(t.dataset.row||null)===v))}function j(){let t=n("filing-range"),e=o.records.findIndex(i=>i.key===h);t.value=e,t.setAttribute("aria-valuetext",o.records[e].form+", filed "+o.records[e].filed);for(let i of n("timeline-stops").querySelectorAll("button"))i.dataset.timeline===h?i.setAttribute("aria-current","step"):i.removeAttribute("aria-current")}function z(t){n("timeline-stops").innerHTML=o.records.map(e=>`<button type="button" data-timeline="${s(e.key)}">${s(M[e.key])}<span>${s(e.filed)} \xB7 ${t==="missing"&&e.key==="amended"?"Unavailable":K(e.amount)}</span></button>`).join(""),j()}function q(){let t=n("scenario").value==="missing"&&h==="amended",e=o.records.find(u=>u.key===h),i=n("evidence-badge");i.textContent=t?"Evidence missing":"Source matched",i.classList.toggle("warn",t),n("filing-tabs").innerHTML=o.records.map(u=>`<button type="button" data-filing="${s(u.key)}" aria-pressed="${u.key===h}">${s(M[u.key])}</button>`).join("");let r=`<h3 class="source-title" id="excerpt-focus" tabindex="-1">${s(e.form)}</h3>
    <p class="meta">Filed ${s(e.filed)}</p><p class="meta mono">${s(e.accession)}</p>`;if(t){n("evidence-content").innerHTML=r+'<div class="callout warn"><strong>Amendment excerpt unavailable</strong>This test case withholds the amendment evidence. Review is blocked until the filing row can be verified.</div>';return}if(x){n("evidence-content").innerHTML=r+'<div class="callout"><strong>Note 1 \xB7 Restatement</strong>Axon explains that the convertible notes belonged in current liabilities because holders could require repayment. The correction affected classification, with total liabilities unchanged.</div><p class="meta">Summary of issuer disclosure</p>'+D(e,!0);return}let m=e.key==="latest",l=v&&o.bridge.find(u=>u.label===v),g=l?h==="original"&&l.label==="Long-term convertible notes, net"?"Convertible notes, net":l.label:"Total current liabilities",c=l?h==="original"?l.before:l.after:e.displayed,S=l?{"Total liabilities":1793409,"Long-term convertible notes, net":677113}[l.label]??e.other_amount:e.other_amount,w='<th scope="col" class="match">Dec. 31, 2024</th>',y=`<th scope="col">Dec. 31, ${s(e.other_year)}</th>`,k=`<td class="amount match">${l&&c===0?"&mdash;":d.format(c)}</td>`,a=`<td class="amount">${d.format(l&&!m?S:e.other_amount)}</td>`;n("evidence-content").innerHTML=r+`<div class="excerpt"><div class="location">Item 8 \xB7 Consolidated Balance Sheets \xB7 USD thousands</div>
    <table aria-label="Filing row excerpt"><thead><tr><th scope="col">Line item</th>${m?y+w:w+y}</tr></thead>
    <tbody><tr><th scope="row">${s(g)}</th>${m?a+k:k+a}</tr></tbody></table></div>`+D(e,!1,g,c)}function X(t){let e=t==="missing",i=t==="eval",[r,m,l]=o.records;n("metrics").innerHTML='<div class="finding-note"><span class="finding-kicker">THE CHANGE</span><span>Convertible notes moved from long-term to current. Total liabilities were unchanged.</span></div>',z(t);let g=o.records.map((a,u)=>e&&a.key===m.key?'<td class="amount"><span class="pill warn">Unavailable</span></td>':`<td class="amount"><button class="citation" data-cite="${s(a.key)}" type="button"
        aria-label="Inspect ${s(a.title)}: ${d.format(a.displayed)} USD thousands"
        aria-pressed="false">${d.format(a.displayed)}<span class="cite-id" aria-hidden="true">${u+1}</span></button></td>`).join(""),c='<div class="callout"><strong>Convertible notes moved to current liabilities.</strong> The amendment reports the reclassification and confirms that total liabilities did not change. <button type="button" id="disclosure">Read Note 1</button></div>';e&&(c='<div class="callout warn"><strong>Verification blocked</strong>The original and comparative remain visible for inspection. The amendment is needed to verify the reclassification and complete the evidence export.</div>'),i&&(c=`<div class="callout warn"><strong>Test case \xB7 Correct filing, wrong period column</strong>A candidate answer selected ${d.format(l.other_amount)} from the 2025 column. The requested 2024 comparative is ${d.format(l.displayed)}. <button id="eval-source" type="button">Compare the columns</button></div>`);let S=e?"Needs review":{reclassification:"Reclassification confirmed",total_changed:"Total liabilities changed",needs_review:"Needs review"}[o.classification],w=e?"":o.bridge.map((a,u)=>`<tr class="${u===o.bridge.length-1?"net":""}"><th scope="row">${s(a.label)}</th>
    <td class="amount"><button class="citation" type="button" data-cite="original" data-row="${s(a.label)}">${d.format(a.before)}</button></td><td class="amount"><button class="citation" type="button" data-cite="amended" data-row="${s(a.label)}">${d.format(a.after)}</button></td>
    <td class="amount"><button class="citation change-cite" type="button" data-note="true">${a.change>0?"+":a.change<0?"-":""}${d.format(Math.abs(a.change))}</button></td></tr>`).join(""),y=`<section class="bridge" id="reconciliation"><h3>${s(S)}</h3><div class="body">${e?'<p class="meta">The amendment evidence is unavailable in this test. Classification is withheld.</p>':`<div class="table-wrap"><table aria-label="Reclassification reconciliation in USD thousands"><thead><tr><th scope="col">USD thousands</th><th scope="col" class="amount">Original</th><th scope="col" class="amount">Amended</th><th scope="col" class="amount">Change</th></tr></thead><tbody>${w}</tbody></table></div><p class="meta">The classification compares total liabilities and checks whether current and long-term changes offset.</p>${D(m,!0)}`}</div></section>`,k=`<div class="mobile-comparison" aria-label="Filing comparison in USD thousands"><div class="mobile-comparison-heading"><span>Current liabilities</span><span>USD thousands</span></div>${o.records.map(a=>`<div class="mobile-filing"><div><strong>${a.key==="latest"?"Later filing":s(M[a.key])}</strong><span>${s(a.form)} &middot; ${s(a.filed)}</span></div>${e&&a.key==="amended"?'<span class="pill warn">Unavailable</span>':`<button class="citation mobile-value" data-cite="${s(a.key)}" type="button" aria-label="Inspect ${s(a.title)}: ${d.format(a.displayed)} USD thousands">${d.format(a.displayed)}<small>View evidence &rarr;</small></button>`}</div>`).join("")}</div>`;n("case-content").innerHTML=k+'<div class="table-wrap desktop-comparison"><table aria-label="Axon filing comparison in USD thousands"><thead><tr><th scope="col">Line item<br>USD thousands</th>'+o.records.map(a=>`<th scope="col" class="amount">${s(a.title)}<br>${s(a.form)}</th>`).join("")+`</tr></thead><tbody><tr><th scope="row">${s(o.item)}</th>${g}</tr></tbody></table></div>`+c+y,n("disclosure")?.addEventListener("click",()=>p("amended",!0,!0)),n("eval-source")?.addEventListener("click",()=>p("latest",!0));for(let a of document.querySelectorAll("[data-note]"))a.addEventListener("click",()=>p("amended",!0,!0));for(let a of document.querySelectorAll("[data-cite]"))a.addEventListener("click",()=>p(a.dataset.cite,!0,!1,a.dataset.row||null));F()}function J(t){let e=t==="missing",i=t==="eval",[r,,m]=o.records,l=e?"Blocked":i?"Eval failed":"Ready for inspection",g=e?"Amendment evidence unavailable.":i?"Candidate answer failed the fiscal-period check.":"Three statement figures match the recorded XBRL facts.";n("review-content").innerHTML=`<div class="status-box"><span class="pill ${e||i?"warn":""}">${N(e?"review":i?"fail":"pass",l).outerHTML}</span>
    <h3>${e?"Amendment evidence is missing.":i?"The selected period does not match.":"All three filing figures matched."}</h3><p>${g}</p></div>
    <ul class="review-facts"><li>December 31, 2024 reporting period</li><li>USD thousands converted to base USD</li>${i?"<li>Candidate used December 31, 2025</li>":""}</ul>
    <details><summary>Calculation inputs</summary><p>Latest comparative minus original, using Decimal in the offline build.</p>
    <p class="amount">${T.format(m.amount)} \u2212 ${T.format(r.amount)} = ${T.format(o.delta)}</p></details>
    <details><summary>Recorded execution</summary><ol><li>Read Axon Company Concept fixture for <code>${s(o.tag)}</code>.</li><li>Match by filing accession and reporting date.</li><li>Cross-check the cited balance-sheet amounts before computing change.</li></ol>
    <p>Evidence hash <code class="mono">${s(o.evidence_sha256)}</code></p></details>`;let c=n("export");c.setAttribute("aria-disabled",String(e)),c.tabIndex=e?-1:0,e?c.removeAttribute("href"):c.href="/demo/axon-evidence.csv",n("announcement").textContent=l}function $(){let t=n("scenario").value;h=t==="eval"?"latest":"amended",x=!1,v=null,C("comparison"),X(t),q(),J(t)}function A(t){b=t;let e=f[t];if(n("scenario").value=e.mode??"review",$(),p(e.key,!1),e.bridge){let i=n("reconciliation");n("case-content").prepend(i),i.classList.add("featured"),i.open=!0}else e.mode||C("evidence");n("guide").hidden=!1,n("guide-count").textContent=`SAMPLE AUDIT \xB7 ${t+1} OF ${f.length}`,n("guide-title").textContent=e.title,n("guide-copy").textContent=e.copy,n("guide-progress").innerHTML=f.map((i,r)=>r<=t?'<span class="done"></span>':"<span></span>").join(""),n("guide-back").disabled=t===0,n("guide-next").textContent=t===f.length-1?"Finish":"Next",n("guide-title").focus()}function E(t){b=-1,n("guide").hidden=!0,t&&n("run-audit").focus()}async function Q(){let t=await fetch("/demo/axon-review.json");if(!t.ok)throw new Error("Evidence unavailable");o=await t.json();let e=n("revision");e.textContent=o.revision.slice(0,7),e.href="https://github.com/cabbilger/financial-services-prototype/commit/"+o.revision,n("scenario").addEventListener("change",()=>{E(!1),$()}),n("run-audit").addEventListener("click",()=>A(0));for(let i of document.querySelectorAll("[data-hero-note]"))i.addEventListener("click",()=>p("amended",!0,!0));n("guide-back").addEventListener("click",()=>A(b-1)),n("guide-next").addEventListener("click",()=>{b===f.length-1?(n("scenario").value="review",$(),E(!0)):A(b+1)}),n("guide-exit").addEventListener("click",()=>E(!0)),n("filing-range").addEventListener("input",i=>{p(o.records[Number(i.target.value)].key,!1)}),n("timeline-stops").addEventListener("click",i=>{let r=i.target.closest("[data-timeline]");r&&p(r.dataset.timeline,!0)}),n("filing-tabs").addEventListener("click",i=>{let r=i.target.closest("[data-filing]");r&&(p(r.dataset.filing,!1),n("filing-tabs").querySelector('[aria-pressed="true"]').focus())});for(let i of document.querySelectorAll("[data-panel]"))i.addEventListener("click",()=>C(i.dataset.panel));n("drawer").addEventListener("click",()=>{let i=n("grid").classList.toggle("review-closed");n("drawer").textContent=i?"Show review":"Hide review",n("drawer").setAttribute("aria-expanded",String(!i))}),$(),n("grid").setAttribute("aria-busy","false")}Q().catch(()=>{n("load-error").hidden=!1,n("grid").hidden=!0,n("export").removeAttribute("href"),n("scenario").disabled=!0,n("run-audit").disabled=!0,n("announcement").textContent="Could not load the evidence."});
