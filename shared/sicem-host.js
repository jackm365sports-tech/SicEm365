/* =========================================================================
   SicEm365 iframe host script  ·  v1.0.1
   This one goes on the SicEm365.com side (article page / site template),
   NOT inside the tools. Add it once and every SicEm365 embed on the page
   sizes itself to its content: no scroll bars, no dead space.

     <script src="https://YOUR-GITHUB-PAGES-ADDRESS/shared/sicem-host.js" defer></script>

   or paste this whole file inside <script> … </script> in the article/template.
   Safe to include more than once on a page; only the first copy runs.

   It works for embeds from any repo (it matches each message to the iframe
   that sent it), so coworkers' tools hosted elsewhere are covered too.
   It also understands the older transfer portal tracker messages (tp27:…),
   so it can replace the snippet that tracker uses today.
   ========================================================================= */
(function () {
  'use strict';
  if (window.__s365Host) return;
  window.__s365Host = '1.0.1';

  var PREFIXES = ['sicem', 'tp27'];   // message families this script answers
  var sized = [];                     // [{ frame, prefix }]

  function frameFor(win) {
    var frames = document.getElementsByTagName('iframe');
    for (var i = 0; i < frames.length; i++) if (frames[i].contentWindow === win) return frames[i];
    return null;
  }
  function post(frame, prefix, data) {
    try { data.type = prefix + ':' + data.type; frame.contentWindow.postMessage(data, '*'); } catch (e) {}
  }

  // A tool reports its height -> size its iframe.
  window.addEventListener('message', function (e) {
    var d = e.data;
    if (!d || typeof d !== 'object' || typeof d.type !== 'string') return;
    var parts = d.type.split(':');
    if (parts[1] !== 'height' || PREFIXES.indexOf(parts[0]) < 0) return;
    var h = Math.round(+d.height);
    if (!h || h < 20 || h > 50000) return;
    var frame = frameFor(e.source);
    if (!frame) return;
    frame.style.height = h + 'px';
    frame.style.overflow = 'hidden';
    frame.setAttribute('scrolling', 'no');
    if (!frame.style.width) frame.style.width = '100%';
    frame.style.border = frame.style.border || '0';
    if (!sized.some(function (s) { return s.frame === frame; })) sized.push({ frame: frame, prefix: parts[0] });
    sendViewport();
  });

  // Tell each sized tool which slice of it the reader can see (for pop-up cards).
  var queued = false;
  function sendViewport() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () {
      queued = false;
      var vh = window.innerHeight || document.documentElement.clientHeight;
      sized = sized.filter(function (s) { return document.contains(s.frame); });
      sized.forEach(function (s) {
        var r = s.frame.getBoundingClientRect();
        if (r.bottom < 0 || r.top > vh) return;
        var top = Math.max(0, -r.top);
        var height = Math.min(vh, r.bottom) - Math.max(0, r.top);
        post(s.frame, s.prefix, { type: 'viewport', top: Math.round(top), height: Math.round(height) });
      });
    });
  }
  window.addEventListener('scroll', sendViewport, { passive: true });
  window.addEventListener('resize', sendViewport);

  // Ask every iframe to report its height (covers tools that loaded before this script).
  function hello(frame) { PREFIXES.forEach(function (p) { post(frame, p, { type: 'hello' }); }); }
  function helloAll() { Array.prototype.forEach.call(document.getElementsByTagName('iframe'), hello); }
  document.addEventListener('load', function (e) { if (e.target && e.target.tagName === 'IFRAME') hello(e.target); }, true);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', helloAll); else helloAll();
  window.addEventListener('load', helloAll);
})();
