/* =========================================================================
   SicEm365 shared embed helpers  ·  v1.0.4
   Load it before a tool's own script:
     <script src="shared/sicem-embed.js?v=1.0.4"></script>
   Then, in the tool:
     const app = S365.init('#my-tool');      // starts iframe auto-height
     const n   = S365.num('n', 3, 1, 10);    // ?n=5 in the iframe URL
     S365.loadCsv(url).then(rows => ...);    // published Google Sheet tab
   Everything lives on one global object, window.S365.
   ========================================================================= */
(function () {
  'use strict';
  if (window.S365) return;

  var VERSION = '1.0.4';

  // Repo root, worked out from where this file was loaded (…/shared/sicem-embed.js),
  // so logos/ and headshots/ resolve the same way from any tool.
  var me = document.currentScript;
  var ROOT = me && me.src ? new URL('../', me.src).href : './';

  var S365 = {
    version: VERSION,
    root: ROOT,          // where the shared files live (the SicEm365 repo), whatever repo the tool is in
    // Image folders. Default: the shared libraries in the SicEm365 repo.
    // A tool hosted in another repo can point either one at its own folder, e.g.
    //   S365.paths.headshots = 'headshots/';            (next to the tool's own file)
    //   S365.paths.headshots = 'https://name.github.io/repo/headshots/';
    paths: { logos: ROOT + 'logos/', headshots: ROOT + 'headshots/' },
    embedded: window.parent !== window,
    tz: 'America/Chicago'
  };

  /* ---- URL settings (?n=3&sport=fb) ------------------------------------- */
  var params = new URLSearchParams(location.search);
  S365.param = function (name, fallback) {
    var v = params.get(name);
    return v === null || v === '' ? (fallback === undefined ? null : fallback) : v;
  };
  S365.num = function (name, fallback, min, max) {
    var v = parseFloat(params.get(name));
    if (isNaN(v)) v = fallback;
    if (min != null) v = Math.max(min, v);
    if (max != null) v = Math.min(max, v);
    return v;
  };
  S365.flag = function (name, fallback) {
    var v = params.get(name);
    if (v === null) return !!fallback;
    return !/^(0|false|no|off)$/i.test(v);
  };
  S365.list = function (name, fallback) {
    var v = params.get(name);
    return v ? v.split(',').map(function (s) { return s.trim(); }).filter(Boolean) : (fallback || []);
  };

  /* ---- iframe auto-height ------------------------------------------------
     The tool tells the article page how tall it is; shared/sicem-host.js on
     the SicEm365 page sizes the iframe to match, so there is no scroll bar.
     Messages:  tool -> page  {type:'sicem:height', height, id}
                page -> tool  {type:'sicem:hello'}            (send height again)
                page -> tool  {type:'sicem:viewport', top, height}
                              (the slice of the iframe the reader can see,
                               used to centre pop-up cards)               */
  S365.viewport = null;
  var viewportFns = [];
  S365.onViewport = function (fn) { viewportFns.push(fn); };

  S365.init = function (rootEl, opts) {
    opts = opts || {};
    var root = typeof rootEl === 'string' ? document.querySelector(rootEl) : rootEl;
    if (!root) throw new Error('S365.init: root element not found');
    var id = opts.id || root.id || 'sicem-tool';
    var last = 0, queued = false;

    document.documentElement.style.background = 'transparent';
    document.body.style.margin = '0';
    document.body.style.background = 'transparent';
    if (S365.embedded) document.documentElement.classList.add('s365-embedded');

    function measure() {
      queued = false;
      if (!S365.embedded) return;
      var r = root.getBoundingClientRect();
      var h = Math.ceil(r.bottom + window.scrollY + (opts.extra || 0));
      // Absolutely-positioned pop-ups can reach below the frame; include them.
      root.querySelectorAll('.s365-modal').forEach(function (m) {
        h = Math.max(h, Math.ceil(m.getBoundingClientRect().bottom + window.scrollY + 16));
      });
      if (Math.abs(h - last) > 1) {
        last = h;
        try { window.parent.postMessage({ type: 'sicem:height', height: h, id: id }, '*'); } catch (e) {}
      }
    }
    function report() { if (!queued) { queued = true; requestAnimationFrame(measure); } }

    if (S365.embedded) {
      if (window.ResizeObserver) new ResizeObserver(report).observe(root);
      window.addEventListener('load', report);
      window.addEventListener('resize', report);
      // Images that finish loading late change the height.
      root.addEventListener('load', report, true);
      window.addEventListener('message', function (e) {
        if (e.source !== window.parent || !e.data || typeof e.data !== 'object') return;
        if (e.data.type === 'sicem:hello') { last = 0; report(); }
        if (e.data.type === 'sicem:viewport') {
          S365.viewport = { top: Math.max(0, +e.data.top || 0), height: +e.data.height || 0 };
          viewportFns.forEach(function (fn) { try { fn(S365.viewport); } catch (err) {} });
        }
      });
      report();
    }
    return { root: root, id: id, resize: function () { last = 0; report(); } };
  };

  /* ---- Google Sheets -----------------------------------------------------
     loadCsv(url)            a tab "Published to the web" as CSV (sheet can stay private)
     loadSheet(sheetId, gid) a sheet shared "anyone with the link can view" (gviz feed)
     Both resolve to an array of objects keyed by the header row:
       [{ Opponent: 'TCU', Date: Date, Home: true, ... }, ...]
     Numbers become numbers, TRUE/FALSE become booleans, m/d/yyyy becomes a Date. */
  S365.parseCsv = function (text) {
    var rows = [], row = [], cell = '', q = false;
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (q) {
        if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; }
        else cell += ch;
      } else if (ch === '"') q = true;
      else if (ch === ',') { row.push(cell); cell = ''; }
      else if (ch === '\n' || ch === '\r') {
        if (ch === '\r' && text[i + 1] === '\n') i++;
        row.push(cell); rows.push(row); row = []; cell = '';
      } else cell += ch;
    }
    if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
    return rows;
  };
  function typed(raw) {
    var t = String(raw).trim();
    if (t === '') return null;
    var m = t.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})(?:\s+(\d{1,2}):(\d{2})(?::\d{2})?\s*([AP]M)?)?$/i);
    if (m) {
      var hr = m[4] ? +m[4] : 0;
      if (m[6]) { hr = hr % 12 + (/p/i.test(m[6]) ? 12 : 0); }
      return new Date(+m[3], +m[1] - 1, +m[2], hr, m[5] ? +m[5] : 0);
    }
    if (/^(TRUE|FALSE)$/i.test(t)) return /^TRUE$/i.test(t);
    if (/^-?\d+(\.\d+)?$/.test(t)) return Number(t);
    return t;
  }
  S365.typed = typed;
  function toObjects(rows) {
    rows = rows.filter(function (r) { return r.some(function (c) { return String(c).trim() !== ''; }); });
    if (!rows.length) return [];
    var head = rows[0].map(function (h) { return String(h).trim(); });
    return rows.slice(1).map(function (r) {
      var o = {};
      head.forEach(function (h, i) { if (h) o[h] = typed(r[i] == null ? '' : r[i]); });
      return o;
    });
  }
  S365.loadCsv = function (url) {
    var sep = url.indexOf('?') < 0 ? '?' : '&';
    return fetch(url + sep + '_=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.text(); })
      .then(function (t) { return toObjects(S365.parseCsv(t)); });
  };
  // Build a published-CSV URL from the "2PACX-…" id and a tab gid.
  S365.csvUrl = function (pubId, gid) {
    return 'https://docs.google.com/spreadsheets/d/e/' + pubId + '/pub?single=true&output=csv&gid=' + gid;
  };
  S365.loadSheet = function (sheetId, gid) {
    return new Promise(function (resolve, reject) {
      var cb = 's365Feed_' + Math.random().toString(36).slice(2);
      var s = document.createElement('script'), done = false;
      function finish() { if (done) return false; done = true; clearTimeout(timer); delete window[cb]; s.remove(); return true; }
      window[cb] = function (resp) {
        if (!finish()) return;
        if (!resp || resp.status === 'error') return reject(new Error('Sheet feed error'));
        var cols = resp.table.cols.map(function (c) { return (c.label || '').trim(); });
        resolve(resp.table.rows.map(function (r) {
          var o = {};
          cols.forEach(function (h, i) {
            if (!h) return;
            var c = r.c[i], v = c ? c.v : null;
            if (typeof v === 'string') {
              var d = v.match(/^Date\((\d+),(\d+),(\d+)(?:,(\d+),(\d+)(?:,(\d+))?)?\)$/);
              if (d) v = new Date(+d[1], +d[2], +d[3], +(d[4] || 0), +(d[5] || 0), +(d[6] || 0));
            }
            o[h] = v === '' ? null : v;
          });
          return o;
        }));
      };
      s.onerror = function () { if (finish()) reject(new Error('Sheet feed blocked')); };
      var timer = setTimeout(function () { if (finish()) reject(new Error('Sheet feed timed out')); }, 15000);
      s.src = 'https://docs.google.com/spreadsheets/d/' + sheetId + '/gviz/tq?gid=' + gid + '&headers=1&tqx=' +
        encodeURIComponent('out:json;responseHandler:' + cb) + '&_=' + Date.now();
      document.head.appendChild(s);
    });
  };
  // A file from the shared SicEm365 repo, e.g. 'metrics/football.json' (kept fresh by the
  // update-metrics GitHub Action). Full https addresses work too, for files in other repos.
  S365.loadJson = function (path) {
    var url = /^https?:/.test(path) ? path : ROOT + path;
    return fetch(url + (url.indexOf('?') < 0 ? '?' : '&') + '_=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
  };

  /* ---- Names, logos and headshots ----------------------------------------
     File names in /logos and /headshots are lowercase with hyphens:
       "Texas A&M" -> texas-a-and-m   "Saint Mary's" -> saint-marys
       "Iowa St."  -> iowa-state      "Miami (OH)"   -> miami-oh             */
  S365.slug = function (name) {
    return String(name || '').toLowerCase().trim()
      .normalize('NFD').replace(/[̀-ͯ]/g, '')
      .replace(/&/g, ' and ')
      .replace(/['’.]/g, '')
      .replace(/\bst$/, 'state')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '');
  };
  // Names that don't slug to their file name. Add to this list as you find them.
  S365.logoAlias = {
    'brigham-young': 'byu', 'central-florida': 'ucf', 'texas-christian': 'tcu',
    'southern-methodist': 'smu', 'southern-california': 'usc', 'louisiana-state': 'lsu',
    'texas-am': 'texas-a-and-m', 'tamu': 'texas-a-and-m', 'prairie-view': 'prairie-view-a-and-m',
    'mississippi': 'ole-miss', 'miami-fl': 'miami', 'miami-ohio': 'miami-oh', 'pitt': 'pittsburgh',
    'sfa': 'stephen-f-austin', 'sam-houston-state': 'sam-houston', 'utsa-roadrunners': 'utsa',
    'connecticut': 'uconn', 'massachusetts': 'umass', 'louisiana-monroe': 'ulm', 'cal': 'california',
    'north-carolina-state': 'nc-state', 'ole-miss-rebels': 'ole-miss', 'bu': 'baylor-bu',
    // Conferences (logo files are short names: big-12, sec, acc, big-ten, pac-12, american, ...)
    'big-12-conference': 'big-12', 'southeastern-conference': 'sec', 'atlantic-coast-conference': 'acc',
    'big-ten-conference': 'big-ten', 'pac-12-conference': 'pac-12', 'american-conference': 'american',
    'american-athletic-conference': 'american', 'aac': 'american', 'mountain-west-conference': 'mountain-west', 'mwc': 'mountain-west',
    'sun-belt-conference': 'sun-belt', 'mid-american-conference': 'mac', 'cusa': 'conference-usa', 'c-usa': 'conference-usa',
    'big-east-conference': 'big-east', 'west-coast-conference': 'wcc', 'atlantic-10-conference': 'atlantic-10', 'a-10': 'atlantic-10',
    'a10': 'atlantic-10', 'missouri-valley-conference': 'missouri-valley', 'mvc': 'missouri-valley',
    'missouri-valley-football-conference': 'missouri-valley', 'mvfc': 'missouri-valley', 'southern-conference': 'socon',
    'southland-conference': 'southland', 'southwestern-athletic-conference': 'swac', 'mid-eastern-athletic-conference': 'meac',
    'ohio-valley-conference': 'ovc', 'northeast-conference': 'nec', 'big-sky-conference': 'big-sky', 'big-south-conference': 'big-south',
    'big-west-conference': 'big-west', 'coastal-athletic-association': 'caa', 'horizon-league': 'horizon', 'ivy': 'ivy-league',
    'metro-atlantic-athletic-conference': 'maac', 'atlantic-sun-conference': 'asun', 'atlantic-sun': 'asun', 'summit': 'summit-league',
    'patriot': 'patriot-league', 'western-athletic-conference': 'wac', 'united-athletic-conference': 'uac',
    'pioneer-football-league': 'pioneer', 'america-east-conference': 'america-east', 'b1g': 'big-ten', 'big-xii': 'big-12'
  };
  // These logo files are SVG; everything else is PNG.
  S365.svgLogos = ['appalachian-state', 'ball-state', 'bowling-green', 'central-michigan', 'charlotte', 'delaware',
    'eastern-michigan', 'jacksonville-state', 'james-madison', 'kennesaw-state', 'liberty', 'north-texas',
    'northern-illinois', 'old-dominion', 'sacramento-state', 'ulm', 'umass'];
  S365.logoUrl = function (team) {
    var s = S365.slug(team);
    s = S365.logoAlias[s] || s;
    return S365.paths.logos + s + (S365.svgLogos.indexOf(s) >= 0 ? '.svg' : '.png');
  };
  S365.headshotUrl = function (name, ext) {
    return S365.paths.headshots + S365.slug(name) + '.' + (ext || 'jpg');
  };
  S365.initials = function (name) {
    var w = String(name || '').replace(/[^A-Za-z0-9 &]/g, ' ').split(/\s+/).filter(Boolean);
    if (!w.length) return '?';
    if (w.length === 1) return w[0].slice(0, 3).toUpperCase();
    return w.slice(0, 3).map(function (x) { return x[0]; }).join('').toUpperCase();
  };
  // HTML for a logo. If the file is missing it tries the other format, then `fallbackSrc`
  // (e.g. a logo address from ESPN's data), then shows initials.
  // size: 'sm' | 'md' | 'lg'.  extra: more classes, e.g. 's365-logo--chip'.
  S365.logo = function (team, size, extra, fallbackSrc) {
    var cls = 's365-logo' + (size && size !== 'md' ? ' s365-logo--' + size : '') + (extra ? ' ' + extra : '');
    return '<img class="' + cls + '" src="' + S365.logoUrl(team) + '" alt="' + S365.esc(team) + '" loading="lazy" ' +
      'data-s365-name="' + S365.esc(team) + '"' + (fallbackSrc ? ' data-s365-fallback="' + S365.esc(fallbackSrc) + '"' : '') +
      ' onerror="S365._logoFail(this)">';
  };
  S365.headshot = function (name, size, src) {
    var cls = 's365-head' + (size && size !== 'md' ? ' s365-head--' + size : '');
    return '<img class="' + cls + '" src="' + S365.esc(src || S365.headshotUrl(name)) + '" alt="' + S365.esc(name) + '" loading="lazy" ' +
      'onerror="this.onerror=null;this.removeAttribute(\'src\');this.alt=\'\'">';
  };
  S365._logoFail = function (img) {
    var src = img.getAttribute('src') || '';
    var step = img.dataset.s365Step || '';
    if (!step) {                                   // 1. other file type in the library
      img.dataset.s365Step = 'ext';
      img.src = /\.png$/.test(src) ? src.replace(/\.png$/, '.svg') : src.replace(/\.svg$/, '.png');
      return;
    }
    if (step === 'ext' && img.dataset.s365Fallback) {   // 2. fallback address
      img.dataset.s365Step = 'fallback';
      img.src = img.dataset.s365Fallback;
      return;
    }
    var span = document.createElement('span');      // 3. initials
    span.className = img.className.replace('s365-logo ', 's365-logo s365-logo-fallback ');
    span.setAttribute('role', 'img');
    span.setAttribute('aria-label', img.alt);
    span.textContent = S365.initials(img.dataset.s365Name || img.alt);
    img.replaceWith(span);
  };

  /* ---- Dates (always shown in Central time) ------------------------------ */
  function fmt(d, o) { return new Intl.DateTimeFormat('en-US', Object.assign({ timeZone: S365.tz }, o)).format(d); }
  S365.toDate = function (v) {
    if (v instanceof Date) return v;
    if (v == null || v === '') return null;
    var d = typeof v === 'string' && /^\d{1,2}\/\d{1,2}\/\d{4}/.test(v) ? typed(v) : new Date(v);
    return d instanceof Date && !isNaN(d) ? d : null;
  };
  S365.fmtDate = function (v, style) {
    var d = S365.toDate(v); if (!d) return '';
    if (style === 'short') return fmt(d, { month: 'numeric', day: 'numeric' });                       // 9/5
    if (style === 'long') return fmt(d, { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });
    return fmt(d, { weekday: 'short', month: 'short', day: 'numeric' });                              // Sat, Sep 5
  };
  S365.fmtTime = function (v) {
    var d = S365.toDate(v); if (!d) return '';
    return fmt(d, { hour: 'numeric', minute: '2-digit' }).replace(':00', '') + ' CT';                // 6:30 PM CT
  };
  // "in 3d 4h", "in 45m", "now"
  S365.until = function (v) {
    var d = S365.toDate(v); if (!d) return '';
    var ms = d - Date.now(); if (ms <= 0) return 'now';
    var m = Math.floor(ms / 60000), days = Math.floor(m / 1440), h = Math.floor(m % 1440 / 60);
    return 'in ' + (days ? days + 'd ' + h + 'h' : h ? h + 'h ' + (m % 60) + 'm' : (m % 60) + 'm');
  };

  /* ---- Small helpers ----------------------------------------------------- */
  S365.esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  S365.isBaylor = function (team) { return /^baylor(-bu)?$/.test(S365.slug(team)); };
  // Status block: S365.status(el, 'loading' | 'empty' | 'error', 'message')
  S365.status = function (el, kind, msg) {
    var text = msg || { loading: 'Loading…', empty: 'Nothing to show yet.', error: 'This could not load right now. Please refresh the page.' }[kind] || '';
    el.innerHTML = '<div class="s365-status s365-status--' + kind + '" role="status">' + S365.esc(text) + '</div>';
  };
  // Footer line every tool can use: S365.footer('Source: Baylor Athletics', '1.0.01')
  S365.footer = function (left, build) {
    return '<footer class="s365-footer"><span>' + (left || '') + '</span>' +
      '<span><a href="https://www.sicem365.com" target="_blank" rel="noopener">SicEm365.com</a>' +
      (build ? ' <span class="s365-build">· build ' + S365.esc(build) + '</span>' : '') + '</span></footer>';
  };

  window.S365 = S365;
})();
