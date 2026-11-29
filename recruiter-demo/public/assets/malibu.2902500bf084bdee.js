var m=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var p=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var h=`<!-- @license lucide-static v1.77.0 - ISC -->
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
`;var T={arrow:m,pass:p,review:h,fail:g};function E(e){let t=T[e].replace("<svg",'<svg aria-hidden="true" focusable="false"').replace(/(width|height)="24"/g,'$1="16"'),o=new DOMParser().parseFromString(t,"image/svg+xml").documentElement;return document.importNode(o,!0)}function l(e,t){let o=document.createElement("span");return o.className="wb-status wb-status-"+e,o.append(E(e),t),o}function b(e,t){document.querySelector('[data-check="'+e+'"]').prepend(l(t?"pass":"fail",t?"Pass":"Fail")," ")}var $="https://www.sec.gov/Archives/edgar/data",f=`${$}/1590976/000159097624000070/exhibit991-4q2024earningre.htm`;var a=82237,c=[{label:"Net (loss) income",value:-56443},{label:"(Benefit) provision for income taxes",value:-1342},{label:"Interest (income) expense",value:1842},{label:"Depreciation",value:26178},{label:"Amortization",value:6811},{label:"Goodwill and other intangible asset impairment",value:88389,note:"1"},{label:"Abandonment of construction in process",value:8735,note:"2"},{label:"Litigation settlement",value:0,note:"3"},{label:"Professional fees",value:3096,note:"4"},{label:"Stock-based compensation expense",value:4935,note:"5"},{label:"Adjustments to tax receivable agreement liability",value:36,note:"6"}];function v(e,t){return`${e}#:~:text=${encodeURIComponent(t).replaceAll("-","%2D")}`}function w(e){if(!e.every(Number.isSafeInteger))throw new TypeError("Expected whole USD thousands");let t=e.reduce((o,n)=>o+n,0);if(!Number.isSafeInteger(t))throw new RangeError("Reconciliation exceeds safe integer range");return t}var d=new Intl.NumberFormat("en-US"),s=w(c.map(e=>e.value)),u={label:"Adjusted EBITDA",value:a},x=document.querySelector("#bridge-status"),S=[];function i(e,t,o){let n=document.createElement(e);return n.textContent=t,o&&(n.className=o),n}function A(e){let t=document.querySelector("#source-cell");for(let[o,n]of S)n.setAttribute("aria-pressed",String(o===e));t.replaceChildren(i("dt",e.label),i("dd",`${d.format(e.value)} USD thousands`,"amount"),i("dd",`FY ended June 30, 2024 \xB7 annual column${e.note?` \xB7 Footnote ${e.note}`:""}`,"meta")),document.querySelector("#source-link").href=v(f,"Reconciliation of Net (Loss) Income to Non-GAAP Adjusted EBITDA")}for(let[e,t]of[["GAAP net loss",c[0].value],["Calculated adjusted EBITDA",s]]){let o=i("div","","metric");o.append(i("p",e),i("strong",`${t<0?"\u2212":""}$${(Math.abs(t)/1e3).toFixed(3)}M`)),document.querySelector("#headline").append(o)}for(let e of[...c,u]){let t=i("tr","",e===u?"total-row":""),o=i("th",e.label);o.scope="row";let n=i("td","","amount"),r=i("button",d.format(e.value),"citation");r.type="button",r.setAttribute("aria-label",`Inspect ${e.label}: ${d.format(e.value)} USD thousands`),S.push([e,r]),r.addEventListener("click",()=>{A(e),document.querySelector("#source-panel").focus()}),n.append(r),t.append(o,n),document.querySelector("#bridge-rows").append(t)}A(u);b("arithmetic",s===a);x.replaceChildren(l(s===a?"pass":"fail",s===a?"Ties to filing":"Reconciliation mismatch"));x.classList.toggle("warn",s!==a);document.querySelector("#headline").hidden=!1;document.querySelector("#bridge").hidden=!1;
