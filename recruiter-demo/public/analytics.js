(() => {
  if (navigator.webdriver === true || navigator.globalPrivacyControl === true || navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.msDoNotTrack === '1') return;
  const data = {page:location.pathname, device:screen.width < 768 ? 'mobile' : 'desktop', referrer:''};
  const tag = new URLSearchParams(location.search).get('r');
  if (tag !== null && /^[a-z0-9-]{1,20}$/.test(tag)) data.tag = tag;
  try { if (document.referrer) data.referrer = new URL(document.referrer).hostname.toLowerCase(); } catch { return; }
  navigator.sendBeacon('https://metrics.burkebilger.com/v', new Blob([JSON.stringify(data)],{type:'text/plain'}));
})();
