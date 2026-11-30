import { readFile, writeFile } from 'node:fs/promises';
import { malibuRows, malibuReported, malibuSource, malibuPeriod } from './public/demo/reconciliation.mjs';

const json = async name => JSON.parse(await readFile(new URL('./public/demo/' + name, import.meta.url), 'utf8'));
const [amazon, apple, axon] = await Promise.all([
  json('amazon-review.json'), json('apple-review.json'), json('axon-review.json'),
]);
const format = new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 });
const money = (amount, suffix) => (amount < 0 ? '&#8722;' : '') + '$' + format.format(Math.abs(amount)) + suffix;
const malibu = { company: 'Malibu Boats', period: malibuPeriod, source: malibuSource,
  units: 'USD thousands', reportedAdjustedEbitda: malibuReported, rows: malibuRows };
await writeFile(new URL('./public/demo/malibu-evidence.json', import.meta.url),
  JSON.stringify(malibu, null, 2) + '\n', 'utf8');

const cases = {
  'amazon': {
    period: 'Amazon.com, Inc. / FY2024', title: 'Amazon free cash flow',
    figures: [
      [money(amazon.measures.find(item => item.id === 'basic').amount, 'M'), 'Free cash flow'],
      [money(amazon.measures.find(item => item.id === 'repayments').amount, 'M'), 'After principal repayments'],
    ],
    evidence: 'amazon-review.json',
  },
  'apple-ltm': {
    period: 'Apple Inc. / LTM through June 28, 2025', title: 'Apple trailing twelve-month revenue',
    figures: [
      [money(Number(apple.ltm) / 1000, 'B'), 'Trailing twelve-month revenue'],
      [money(Number(apple.inputs.find(item => item.key === 'annual').value) / 1000, 'B'), 'FY2024 net sales'],
    ],
    evidence: 'apple-review.json',
  },
  'axon-restatement': {
    period: 'Axon Enterprise / FY2024', title: 'Axon liabilities restatement',
    figures: [
      ['+' + money(axon.delta / 1e6, 'M'), 'Change in current liabilities'],
      [money(axon.bridge.find(row => row.label === 'Total liabilities').change * 1000, ''), 'Change in total liabilities'],
    ],
    evidence: 'axon-evidence.csv',
  },
  'malibu-ebitda': {
    period: 'Malibu Boats / FY2024', title: 'Malibu Boats adjusted EBITDA',
    figures: [
      [money(malibuRows[0].value / 1000, 'M'), 'GAAP net loss'],
      [money(malibuReported / 1000, 'M'), 'Adjusted EBITDA'],
    ],
    evidence: 'malibu-evidence.json',
  },
};

export function caseHeader(slug) {
  const { period, title, figures, evidence } = cases[slug];
  return `<section class="wb-case-header" aria-labelledby="case-title">
      <p class="eyebrow">${period.toUpperCase()}</p>
      <h1 id="case-title">${title}</h1>
      <div class="wb-case-summary">
        <dl class="wb-case-figures">
          ${figures.map(([value, label]) => `<div><dt>${label}</dt><dd>${value}</dd></div>`).join('\n          ')}
        </dl>
        <a id="export" class="wb-evidence-export" href="/demo/${evidence}" download>Export evidence <span class="wb-icon" data-icon="download" data-size="16" aria-hidden="true"></span></a>
      </div>
    </section>`;
}
