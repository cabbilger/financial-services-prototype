var v=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var f=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var k=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var C=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var x=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var I={arrow:f,forward:v,pass:k,review:C,fail:x};function B(n){let e=I[n].replace("<svg",'<svg aria-hidden="true" focusable="false"').replace(/(width|height)="24"/g,'$1="16"'),o=new DOMParser().parseFromString(e,"image/svg+xml").documentElement;return document.importNode(o,!0)}function F(n,e){let o=document.createElement("span");return o.className="wb-status wb-status-"+n,o.append(B(n),e),o}function u(n,e){document.querySelector('[data-check="'+n+'"]').prepend(F(e?"pass":"fail",e?"Pass":"Fail")," ")}var s=n=>document.querySelector(n),L={annual:"FY2024 net sales",current:"Current nine months",prior:"Prior nine months"};try{let h=function(i){let t=e.inputs[i];b.forEach((c,a)=>c.setAttribute("aria-pressed",String(a===i))),s("#source-location").textContent=(t.key==="annual"?"2024 Form 10-K":"2025 Form 10-Q")+" \xB7 Consolidated Statements of Operations \xB7 Total net sales",s("#source-accession").textContent="Accession "+t.accession;let r=s("#source-cell");r.replaceChildren();for(let[c,a]of[["Period",t.start+" to "+t.end],["Amount","$"+Number(t.value).toLocaleString("en-US")+" million"],["SEC inline fact",t.fact_id]]){let w=document.createElement("dt"),g=document.createElement("dd");w.textContent=c,g.textContent=a,r.append(w,g)}s("#source-link").href=t.url+"#"+t.fact_id},n=await fetch("/demo/apple-review.json");if(!n.ok)throw new Error("Missing evidence");let e=await n.json(),o=e.inputs.map(i=>BigInt(i.value)),p=o[0]+o[1]-o[2],[l,d,m]=e.inputs,S=new Date(Date.parse(l.end)+864e5).toISOString().slice(0,10);u("period",l.start===m.start&&m.end<l.end&&S===d.start&&d.end===e.period_end&&l.end<d.end),u("arithmetic",p.toString()===e.ltm),s("#ltm-bridge").textContent="Annual + current nine months - prior nine months = $"+p.toLocaleString("en-US")+"M";let b=e.inputs.map((i,t)=>{let r=document.createElement("button");r.type="button",r.className="measure-row";let c=document.createElement("span");c.textContent=(t===0?"":t===1?"+ ":"\u2212 ")+L[i.key];let a=document.createElement("strong");return a.textContent="$"+Number(i.value).toLocaleString("en-US")+"M",r.append(c,a),r.addEventListener("click",()=>h(t)),s("#components").append(r),r});h(0),s("#review").hidden=!1}catch{s("#load-error").hidden=!1}
