import forward from 'lucide-static/icons/arrow-right.svg';
import arrow from 'lucide-static/icons/arrow-up-right.svg';
import pass from 'lucide-static/icons/circle-check.svg';
import review from 'lucide-static/icons/triangle-alert.svg';
import fail from 'lucide-static/icons/octagon-x.svg';

const icons = { arrow, forward, pass, review, fail };
export function icon(name) {
  const source = icons[name].replace('<svg', '<svg aria-hidden="true" focusable="false"')
    .replace(/(width|height)="24"/g, '$1="16"');
  const svg = new DOMParser().parseFromString(source, 'image/svg+xml').documentElement;
  return document.importNode(svg, true);
}

export function status(tone, label) {
  const node = document.createElement('span');
  node.className = 'wb-status wb-status-' + tone;
  node.append(icon(tone), label);
  return node;
}

export function showCheck(name, result) {
  const row = document.querySelector('[data-check="' + name + '"]');
  row.prepend(status(result ? 'pass' : 'fail', result ? 'Pass' : 'Fail'), ' ');
}
