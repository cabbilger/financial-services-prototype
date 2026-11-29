import { showCheck } from "./icons.mjs";

const $ = s => document.querySelector(s);
const labels = {annual:'FY2024 net sales', current:'Current nine months', prior:'Prior nine months'};
try {
 const response = await fetch('/demo/apple-review.json'); if (!response.ok) throw new Error('Missing evidence');
 const data = await response.json();
 const numbers = data.inputs.map(input => BigInt(input.value));
 const computed = numbers[0] + numbers[1] - numbers[2];
 const [annual, current, prior] = data.inputs;
 const nextDay = new Date(Date.parse(annual.end) + 86400000).toISOString().slice(0, 10);
 showCheck('period', annual.start === prior.start && prior.end < annual.end &&
  nextDay === current.start && current.end === data.period_end && annual.end < current.end);
 showCheck('arithmetic', computed.toString() === data.ltm);
 $('#ltm-heading').textContent = '$' + (Number(computed) / 1000).toLocaleString('en-US', {minimumFractionDigits:3, maximumFractionDigits:3}) + 'B in trailing revenue';
 $('#ltm-bridge').textContent = 'Annual + current nine months - prior nine months = $' + computed.toLocaleString('en-US') + 'M';
 const buttons = data.inputs.map((input, index) => {
  const button = document.createElement('button'); button.type='button'; button.className='measure-row';
  const name=document.createElement('span'); name.textContent=(index===0?'':index===1?'+ ':'− ')+labels[input.key];
  const value=document.createElement('strong'); value.textContent='$'+Number(input.value).toLocaleString('en-US')+'M';
  button.append(name,value); button.addEventListener('click',()=>select(index)); $('#components').append(button); return button;
 });
 function select(index) {
  const input=data.inputs[index]; buttons.forEach((button,i)=>button.setAttribute('aria-pressed',String(i===index)));
  $('#source-location').textContent=(input.key==='annual'?'2024 Form 10-K':'2025 Form 10-Q')+' · Consolidated Statements of Operations · Total net sales';
  $('#source-accession').textContent='Accession '+input.accession;
  const dl=$('#source-cell'); dl.replaceChildren();
  for (const [key,value] of [['Period',input.start+' to '+input.end],['Amount','$'+Number(input.value).toLocaleString('en-US')+' million'],['SEC inline fact',input.fact_id]]) { const dt=document.createElement('dt'), dd=document.createElement('dd'); dt.textContent=key; dd.textContent=value; dl.append(dt,dd); }
  $('#source-link').href=input.url+'#'+input.fact_id;
 }
 select(0); $('#review').hidden=false;
} catch { $('#load-error').hidden=false; }
