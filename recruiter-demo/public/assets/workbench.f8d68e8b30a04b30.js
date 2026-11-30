var L=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var A=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var D=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var M=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var B={arrow:A,forward:L,pass:T,review:D,fail:M};function b(e){let o=B[e].replace("<svg",'<svg aria-hidden="true" focusable="false"').replace(/(width|height)="24"/g,'$1="16"'),n=new DOMParser().parseFromString(o,"image/svg+xml").documentElement;return document.importNode(n,!0)}function E(e,o){let n=document.createElement("span");return n.className="wb-status wb-status-"+e,n.append(b(e),o),n}var i=e=>document.getElementById(e),c=new Intl.NumberFormat("en-US"),v=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0}),_=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",minimumFractionDigits:3,maximumFractionDigits:3}),a=e=>String(e).replace(/[&<>"']/g,o=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[o]),O=e=>_.format(Number(e)/1e6)+"M",y={original:"Original",amended:"Amendment",latest:"Comparative"},s,d="amended",k=!1,g=null;function w(e,o=!1,n="Total current liabilities",r=e.displayed){let l=o?"#:~:text=holders%20of%20the%20Notes%20exercised%20this%20put%20option":"#:~:text="+encodeURIComponent(n)+(r===0?"":","+encodeURIComponent(c.format(r)));return'<a class="source-link" target="_blank" rel="noopener noreferrer" href="'+a(e.url+l)+'">'+(o?"Open restatement disclosure":"Open filing at cited text")+" "+b("arrow").outerHTML+"</a>"}function $(e){i("grid").dataset.mobilePanel=e;for(let o of document.querySelectorAll("[data-panel]"))o.setAttribute("aria-pressed",String(o.dataset.panel===e))}function h(e,o,n=!1,r=null){d=e,k=n,g=r,I(),U(),H(),o&&($("evidence"),i("excerpt-focus")?.focus())}function U(){for(let e of document.querySelectorAll("[data-cite]"))e.setAttribute("aria-pressed",String(e.dataset.cite===d&&!k&&(e.dataset.row||null)===g))}function H(){let e=i("filing-range"),o=s.records.findIndex(n=>n.key===d);e.value=o,e.setAttribute("aria-valuetext",s.records[o].form+", filed "+s.records[o].filed);for(let n of i("timeline-stops").querySelectorAll("button"))n.dataset.timeline===d?n.setAttribute("aria-current","step"):n.removeAttribute("aria-current")}function P(){i("timeline-stops").innerHTML=s.records.map(e=>`<button type="button" data-timeline="${a(e.key)}">${a(y[e.key])}<span>${a(e.filed)} \xB7 ${O(e.amount)}</span></button>`).join(""),H()}function I(){let e=s.records.find(u=>u.key===d),o=i("evidence-badge");o.textContent="Source matched",i("filing-tabs").innerHTML=s.records.map(u=>`<button type="button" data-filing="${a(u.key)}" aria-pressed="${u.key===d}">${a(y[u.key])}</button>`).join("");let n=`<h3 class="source-title" id="excerpt-focus" tabindex="-1">${a(e.form)}</h3>
    <p class="meta">Filed ${a(e.filed)}</p><p class="meta mono">${a(e.accession)}</p>`;if(k){i("evidence-content").innerHTML=n+'<div class="callout"><strong>Note 1 \xB7 Restatement</strong>Axon explains that the convertible notes belonged in current liabilities because holders could require repayment. The correction affected classification, with total liabilities unchanged.</div><p class="meta">Summary of issuer disclosure</p>'+w(e,!0);return}let r=e.key==="latest",l=g&&s.bridge.find(u=>u.label===g),f=l?d==="original"&&l.label==="Long-term convertible notes, net"?"Convertible notes, net":l.label:"Total current liabilities",p=l?d==="original"?l.before:l.after:e.displayed,t=l?{"Total liabilities":1793409,"Long-term convertible notes, net":677113}[l.label]??e.other_amount:e.other_amount,m='<th scope="col" class="match">Dec. 31, 2024</th>',x=`<th scope="col">Dec. 31, ${a(e.other_year)}</th>`,S=`<td class="amount match">${l&&p===0?"&mdash;":c.format(p)}</td>`,C=`<td class="amount">${c.format(l&&!r?t:e.other_amount)}</td>`;i("evidence-content").innerHTML=n+`<div class="excerpt"><div class="location">Item 8 \xB7 Consolidated Balance Sheets \xB7 USD thousands</div>
    <table aria-label="Filing row excerpt"><thead><tr><th scope="col">Line item</th>${r?x+m:m+x}</tr></thead>
    <tbody><tr><th scope="row">${a(f)}</th>${r?C+S:S+C}</tr></tbody></table></div>`+w(e,!1,f,p)}function V(){let e=s.records.find(t=>t.key==="amended");i("metrics").innerHTML='<div class="finding-note"><span class="finding-kicker">THE CHANGE</span><span>Convertible notes moved from long-term to current. Total liabilities were unchanged.</span></div>',P();let o=s.records.map((t,m)=>`<td class="amount"><button class="citation" data-cite="${a(t.key)}" type="button"
        aria-label="Inspect ${a(t.title)}: ${c.format(t.displayed)} USD thousands"
        aria-pressed="false">${c.format(t.displayed)}<span class="cite-id" aria-hidden="true">${m+1}</span></button></td>`).join(""),n='<div class="callout"><strong>Convertible notes moved to current liabilities.</strong> The amendment reports the reclassification and confirms that total liabilities did not change. <button type="button" id="disclosure">Read Note 1</button></div>',r={reclassification:"Reclassification confirmed",total_changed:"Total liabilities changed",needs_review:"Needs review"}[s.classification],l=s.bridge.map((t,m)=>`<tr class="${m===s.bridge.length-1?"net":""}"><th scope="row">${a(t.label)}</th>
    <td class="amount"><button class="citation" type="button" data-cite="original" data-row="${a(t.label)}">${c.format(t.before)}</button></td><td class="amount"><button class="citation" type="button" data-cite="amended" data-row="${a(t.label)}">${c.format(t.after)}</button></td>
    <td class="amount"><button class="citation change-cite" type="button" data-note="true">${t.change>0?"+":t.change<0?"-":""}${c.format(Math.abs(t.change))}</button></td></tr>`).join(""),f=`<section class="bridge" id="reconciliation"><h3>${a(r)}</h3><div class="body">${`<div class="table-wrap"><table aria-label="Reclassification reconciliation in USD thousands"><thead><tr><th scope="col">USD thousands</th><th scope="col" class="amount">Original</th><th scope="col" class="amount">Amended</th><th scope="col" class="amount">Change</th></tr></thead><tbody>${l}</tbody></table></div><p class="meta">The classification compares total liabilities and checks whether current and long-term changes offset.</p>${w(e,!0)}`}</div></section>`,p=`<div class="mobile-comparison" aria-label="Filing comparison in USD thousands"><div class="mobile-comparison-heading"><span>Current liabilities</span><span>USD thousands</span></div>${s.records.map(t=>`<div class="mobile-filing"><div><strong>${t.key==="latest"?"Later filing":a(y[t.key])}</strong><span>${a(t.form)} &middot; ${a(t.filed)}</span></div>${`<button class="citation mobile-value" data-cite="${a(t.key)}" type="button" aria-label="Inspect ${a(t.title)}: ${c.format(t.displayed)} USD thousands">${c.format(t.displayed)}<small>View evidence ${b("forward").outerHTML}</small></button>`}</div>`).join("")}</div>`;i("case-content").innerHTML=p+'<div class="table-wrap desktop-comparison"><table aria-label="Axon filing comparison in USD thousands"><thead><tr><th scope="col">Line item<br>USD thousands</th>'+s.records.map(t=>`<th scope="col" class="amount">${a(t.title)}<br>${a(t.form)}</th>`).join("")+`</tr></thead><tbody><tr><th scope="row">${a(s.item)}</th>${o}</tr></tbody></table></div>`+n+f,i("disclosure")?.addEventListener("click",()=>h("amended",!0,!0));for(let t of document.querySelectorAll("[data-note]"))t.addEventListener("click",()=>h("amended",!0,!0));for(let t of document.querySelectorAll("[data-cite]"))t.addEventListener("click",()=>h(t.dataset.cite,!0,!1,t.dataset.row||null));U()}function z(){let[e,,o]=s.records;i("review-content").innerHTML=`<div class="status-box">${E("pass","Pass").outerHTML}
    <h3>All three filing figures matched.</h3><p>Three statement figures match the recorded XBRL facts.</p></div>
    <ul class="review-facts"><li>December 31, 2024 reporting period</li><li>USD thousands converted to base USD</li></ul>
    <details><summary>Calculation inputs</summary><p>Latest comparative minus original, using Decimal in the offline build.</p>
    <p class="amount">${v.format(o.amount)} \u2212 ${v.format(e.amount)} = ${v.format(s.delta)}</p></details>
    <details><summary>Recorded execution</summary><ol><li>Read Axon Company Concept fixture for <code>${a(s.tag)}</code>.</li><li>Match by filing accession and reporting date.</li><li>Cross-check the cited balance-sheet amounts before computing change.</li></ol>
    <p>Evidence hash <code class="mono">${a(s.evidence_sha256)}</code></p></details>`,i("announcement").textContent="Ready for inspection"}function G(){$("comparison"),V(),I(),z()}async function X(){let e=await fetch("/demo/axon-review.json");if(!e.ok)throw new Error("Evidence unavailable");s=await e.json();let o=i("revision");o.textContent=s.revision.slice(0,7),o.href="https://github.com/cabbilger/financial-services-prototype/commit/"+s.revision,i("filing-range").addEventListener("input",n=>{h(s.records[Number(n.target.value)].key,!1)}),i("timeline-stops").addEventListener("click",n=>{let r=n.target.closest("[data-timeline]");r&&h(r.dataset.timeline,!0)}),i("filing-tabs").addEventListener("click",n=>{let r=n.target.closest("[data-filing]");r&&(h(r.dataset.filing,!1),i("filing-tabs").querySelector('[aria-pressed="true"]').focus())});for(let n of document.querySelectorAll("[data-panel]"))n.addEventListener("click",()=>$(n.dataset.panel));i("drawer").addEventListener("click",()=>{let n=i("grid").classList.toggle("review-closed");i("drawer").textContent=n?"Show review":"Hide review",i("drawer").setAttribute("aria-expanded",String(!n))}),G(),i("grid").setAttribute("aria-busy","false")}X().catch(()=>{i("load-error").hidden=!1,i("grid").hidden=!0,i("export").removeAttribute("href"),i("announcement").textContent="Could not load the evidence."});
