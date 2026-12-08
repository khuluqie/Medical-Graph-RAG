/* Pengujian browser sungguhan (Chrome headless + CDP, tanpa dependensi).
 *
 * Menjalankan aplikasi frontend di browser nyata:
 *   load halaman → health badge → empty state → kirim pertanyaan →
 *   jawaban + sumber + graph → klik node (detail) → pertanyaan tanpa graph →
 *   responsif (tab) → screenshot + kumpulkan error konsol.
 *
 * Pakai: node scripts/browser_smoke.cjs
 * Hasil: reports/screenshots/*.png + ringkasan JSON di stdout.
 */
'use strict';

const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');
const path = require('path');

const CHROME_CANDIDATES = [
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
];
const APP_URL = 'http://localhost:5173/';
const CDP_PORT = 9444;
const SHOT_DIR = path.join(__dirname, '..', 'reports', 'screenshots');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function getJson(url, timeoutMs = 5000) {
  return new Promise((resolve, reject) => {
    const req = http.get(url, { timeout: timeoutMs }, (res) => {
      let body = '';
      res.on('data', (c) => (body += c));
      res.on('end', () => {
        try {
          resolve(JSON.parse(body));
        } catch (e) {
          reject(e);
        }
      });
    });
    req.on('timeout', () => req.destroy(new Error('timeout')));
    req.on('error', reject);
  });
}

class CDP {
  constructor(ws) {
    this.ws = ws;
    this.id = 0;
    this.pending = new Map();
    this.consoleErrors = [];
    this.exceptions = [];
    ws.addEventListener('message', (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && this.pending.has(m.id)) {
        const { res, rej } = this.pending.get(m.id);
        this.pending.delete(m.id);
        if (m.error) rej(new Error(m.error.message));
        else res(m.result);
      } else if (m.method === 'Runtime.consoleAPICalled'
                 && m.params.type === 'error') {
        this.consoleErrors.push(
          (m.params.args || []).map((a) => a.value ?? a.description ?? '')
            .join(' ').slice(0, 300));
      } else if (m.method === 'Runtime.exceptionThrown') {
        const d = m.params.exceptionDetails || {};
        this.exceptions.push(
          (d.exception && (d.exception.description || d.exception.value))
          || d.text || 'exception');
      }
    });
  }

  send(method, params = {}) {
    const id = ++this.id;
    this.ws.send(JSON.stringify({ id, method, params }));
    return new Promise((res, rej) => {
      // watchdog: jangan gantung bila Chrome berhenti merespons.
      const timer = setTimeout(() => {
        if (this.pending.delete(id)) {
          rej(new Error(`CDP timeout 15s: ${method}`));
        }
      }, 15000);
      this.pending.set(id, {
        res: (v) => { clearTimeout(timer); res(v); },
        rej: (e) => { clearTimeout(timer); rej(e); },
      });
    });
  }

  async eval(expr) {
    const r = await this.send('Runtime.evaluate', {
      expression: expr, returnByValue: true, awaitPromise: true,
    });
    if (r.exceptionDetails) {
      throw new Error('eval gagal: ' + JSON.stringify(r.exceptionDetails));
    }
    return r.result ? r.result.value : undefined;
  }

  async waitFor(expr, timeoutMs = 15000, intervalMs = 300) {
    const deadline = Date.now() + timeoutMs;
    let last;
    while (Date.now() < deadline) {
      try {
        last = await this.eval(expr);
        if (last) return last;
      } catch (e) { /* DOM belum siap */ }
      await sleep(intervalMs);
    }
    return last;
  }
}

async function screenshot(cdp, name) {
  const { data } = await cdp.send('Page.captureScreenshot', {
    format: 'png', captureBeyondViewport: false,
  });
  const file = path.join(SHOT_DIR, name);
  fs.writeFileSync(file, Buffer.from(data, 'base64'));
  return file;
}

async function main() {
  const chrome = CHROME_CANDIDATES.find((p) => fs.existsSync(p));
  if (!chrome) throw new Error('Chrome/Edge tidak ditemukan');
  fs.mkdirSync(SHOT_DIR, { recursive: true });
  const profile = path.join(require('os').tmpdir(), 'cdp-gragra-profile');
  fs.rmSync(profile, { recursive: true, force: true });

  const proc = spawn(chrome, [
    '--headless=new', '--disable-gpu', '--no-first-run',
    '--no-default-browser-check', '--window-size=1440,900',
    `--remote-debugging-port=${CDP_PORT}`,
    `--user-data-dir=${profile}`,
    'about:blank',
  ], { stdio: 'ignore' });

  const results = [];
  const record = (name, ok, detail) => {
    results.push({ name, ok: !!ok, detail: String(detail ?? '') });
    console.log(`${ok ? 'PASS' : 'FAIL'} — ${name} :: ${detail ?? ''}`);
  };

  try {
    // tunggu DevTools siap
    let targets = null;
    for (let i = 0; i < 60; i++) {
      try {
        targets = await getJson(`http://127.0.0.1:${CDP_PORT}/json/list`);
        if (targets.length) break;
      } catch (e) { /* belum siap */ }
      await sleep(500);
    }
    if (!targets || !targets.length) throw new Error('CDP tidak siap');
    const page = targets.find((t) => t.type === 'page');
    const ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((res, rej) => {
      ws.addEventListener('open', res, { once: true });
      ws.addEventListener('error', rej, { once: true });
    });
    const cdp = new CDP(ws);
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');

    // --- 1. muat aplikasi ------------------------------------------------
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: 1440, height: 900, deviceScaleFactor: 1, mobile: false,
    });
    await cdp.send('Page.navigate', { url: APP_URL });
    const rendered = await cdp.waitFor(
      "document.body && document.body.innerText.includes('Medical GraphRAG')",
      30000);
    record('halaman termuat & React render', rendered,
      'judul aplikasi terlihat');

    const healthOk = await cdp.waitFor(
      "(()=>{const el=document.querySelector('[aria-label=\"Status layanan\"]');"
      + "return el && /connected/.test(el.innerText) "
      + "&& /available|unavailable/.test(el.innerText);})()", 20000);
    record('health badge tampil (neo4j connected)', healthOk,
      await cdp.eval("document.querySelector('[aria-label=\"Status layanan\"]').innerText.replace(/\\n/g,' | ')"));

    const emptyInitial = await cdp.waitFor(
      "document.body.innerText.includes('Tidak ada graph')", 10000);
    record('empty state graph sebelum pertanyaan', emptyInitial,
      "'Tidak ada graph' tampil");
    const shot1 = await screenshot(cdp, '01-initial-desktop.png');

    // --- 2. kirim pertanyaan nyata ---------------------------------------
    await cdp.eval(`(()=>{
      const ta=document.querySelector('textarea[aria-label="Pertanyaan"]');
      const set=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
      set.call(ta,'Apa gejala demam berdarah?');
      ta.dispatchEvent(new Event('input',{bubbles:true}));
      return true;})()`);
    await sleep(300);
    const sent = await cdp.eval(`(()=>{
      const b=[...document.querySelectorAll('button')]
        .find(x=>x.textContent.trim()==='Kirim' && !x.disabled);
      if(!b) return false; b.click(); return true;})()`);
    record('tombol Kirim menekan', sent, 'mengirim pertanyaan');

    // tunggu jawaban (badge status + waktu request)
    const answered = await cdp.waitFor(
      "/request [0-9a-f]{8}/.test(document.body.innerText) || "
      + "document.body.innerText.includes('Tidak ada evidence')",
      120000, 500);
    record('jawaban dirender', answered,
      await cdp.eval("(()=>{const m=document.body.innerText.match(/Hybrid[^\\n]*|Hanya vektor|Tidak ada evidence/);return m?m[0]:'?'})()"));

    const badgeHybrid = await cdp.eval(
      "document.body.innerText.includes('Hybrid (graph + vektor)')");
    record('retrieval status jujur di UI (hybrid)', badgeHybrid, 'badge hybrid');

    const srcCount = await cdp.waitFor(
      "(()=>{const h=[...document.querySelectorAll('h4')]"
      + ".find(x=>/sumber \\(\\d+\\)/i.test(x.innerText));"
      + "return h ? h.innerText : null})()", 10000);
    record('sumber tampil', srcCount && /sumber \(\d+\)/i.test(srcCount)
      && !/sumber \(0\)/i.test(srcCount), srcCount);

    const hasCanvas = await cdp.waitFor(
      '!!document.querySelector("canvas")', 15000);
    record('canvas Cytoscape ter-render', hasCanvas, 'elemen canvas ada');

    const graphCounts = await cdp.waitFor(
      "/\\d+ node · \\d+ edge/.test(document.body.innerText)", 10000);
    record('jumlah node/edge graph tampil', graphCounts,
      (await cdp.eval("(document.body.innerText.match(/\\d+ node · \\d+ edge/)||[''])[0]")));
    const shot2 = await screenshot(cdp, '02-answer-desktop.png');

    // --- 3. klik sungguhan di CANVAS (koordinat render, via hook dev) -----
    async function clickAt(x, y) {
      await cdp.send('Input.dispatchMouseEvent', {
        type: 'mouseMoved', x, y });
      await cdp.send('Input.dispatchMouseEvent', {
        type: 'mousePressed', x, y, button: 'left', clickCount: 1 });
      await cdp.send('Input.dispatchMouseEvent', {
        type: 'mouseReleased', x, y, button: 'left', clickCount: 1 });
    }

    const nodePos = await cdp.eval(`(()=>{
      const cy=window.__cy; if(!cy) return null;
      cy.fit();
      const c=document.querySelector('canvas'); if(!c) return null;
      const r=c.getBoundingClientRect();
      const n=cy.nodes()[0]; const p=n.renderedPosition();
      return {x:Math.round(r.left+p.x), y:Math.round(r.top+p.y),
              id:String(n.id())};})()`);
    if (nodePos) await clickAt(nodePos.x, nodePos.y);
    const canvasDetail = await cdp.waitFor(
      '!!document.querySelector(\'[aria-label="Detail node"]\')', 8000);
    record('klik node di CANVAS → panel detail', canvasDetail,
      nodePos ? `${nodePos.id} @(${nodePos.x},${nodePos.y})` : 'pos null');
    await cdp.eval(`(()=>{const b=document.querySelector(
      '[aria-label="Tutup detail"]'); if(b){b.click(); return true}
      return false})()`);
    await sleep(400);

    // Strategi edge: grid titik di dalam renderedBoundingBox edge terpendek
    // (bezier menjauh dari chord — titik chord selalu meleset).
    const edgeCands = await cdp.eval(`(()=>{
      const cy=window.__cy; if(!cy || cy.edges().length===0) return [];
      cy.fit();
      // Label edge menutupi garis dan TIDAK hit-testable (titik di atas label
      // = miss). Sembunyikan label HANYA di sesi uji ini agar klik dapat
      // menyentuh garisnya; kembali normal saat graph diganti.
      cy.edges().style('label', '');
      // instrumen: hitung apakah tap edge benar-benar fires di cytoscape
      cy.on('tap','edge',()=>{window.__edgeTapped=(window.__edgeTapped||0)+1});
      const c=document.querySelector('canvas'); if(!c) return [];
      const r=c.getBoundingClientRect();
      const arr=cy.edges().toArray().map(e=>{
        const s=e.source().renderedPosition(), t=e.target().renderedPosition();
        return {e, id:String(e.id()),
                len:Math.hypot(t.x-s.x, t.y-s.y)};
      }).sort((a,b)=>a.len-b.len);
      const out=[];
      for (const {e, id} of arr.slice(0,3)) {
        const bb=e.renderedBoundingBox({includeLabels:true});
        const nx=Math.max(4, Math.min(9, Math.round(bb.w/5)));
        const ny=Math.max(4, Math.min(9, Math.round(bb.h/5)));
        for (let i=1;i<nx;i++){
          for (let j=1;j<ny;j++){
            out.push({x:Math.round(r.left+bb.x1+(bb.x2-bb.x1)*i/nx),
                      y:Math.round(r.top +bb.y1+(bb.y2-bb.y1)*j/ny),
                      id});
          }
        }
        const m=e.renderedPosition();
        if (m) out.push({x:Math.round(r.left+m.x), y:Math.round(r.top+m.y),
                         id});
      }
      return out;})()`);
    let edgePanel = false;
    let edgeUsed = null;
    const edgeStats = { miss: 0, node: 0 };
    for (const p of edgeCands) {
      await clickAt(p.x, p.y);
      await sleep(220);
      const state = await cdp.eval(`(()=>{
        const t=document.body.innerText;
        if (/relasi terpilih/i.test(t)) return 'edge';
        const d=document.querySelector('[aria-label="Tutup detail"]');
        if (d) { d.click(); return 'node'; }
        return 'miss';})()`);
      if (state === 'edge') { edgePanel = true; edgeUsed = p; break; }
      if (state === 'node') edgeStats.node++;
      else edgeStats.miss++;
    }
    let edgeDiag = '';
    if (!edgePanel && edgeCands.length) {
      const p0 = edgeCands[0];
      edgeDiag = await cdp.eval(`(()=>{
        const cy=window.__cy;
        const under=document.elementFromPoint(${p0.x}, ${p0.y});
        const sel=cy?cy.$(':selected'):null;
        const sel0=sel&&sel.length?sel[0]:null;
        return ' under='+(under?(under.tagName+(under.getAttribute('aria-label')||'')):'none')
               + ' sel='+(sel?sel.length:-1)
               + (sel0?('('+ (sel0.isEdge()?'edge':'node') +')'):'')
               + ' edgeTapped='+(window.__edgeTapped||0)
               + ' edges='+(cy?cy.edges().length:0);})()`
      ).catch(() => ' diag-gagal');
    }
    record('klik edge di CANVAS → panel relasi', edgePanel,
      edgeUsed ? `${edgeUsed.id} @(${edgeUsed.x},${edgeUsed.y})`
               : `tidak kena (${edgeCands.length} titik; miss=${edgeStats.miss}, node=${edgeStats.node})${edgeDiag}`);
    if (edgePanel) {
      await cdp.eval(`(()=>{const b=[...document.querySelectorAll('button')]
        .find(x=>x.textContent.trim()==='Tutup'); if(b){b.click(); return true}
        return false})()`);
      await sleep(300);
    }
    // pastikan kolom kanan kembali ke daftar (tutup panel apa pun)
    await cdp.eval(`(()=>{
      const d=document.querySelector('[aria-label="Tutup detail"]');
      if(d) d.click();
      const t=[...document.querySelectorAll('button')]
        .find(x=>x.textContent.trim()==='Tutup');
      if(t) t.click();
      return true;})()`);
    await sleep(400);

    // --- 4. klik node via daftar fallback (aksesibilitas) -----------------
    const clicked = await cdp.eval(`(()=>{
      const sec=document.querySelector('[aria-label="Panel knowledge graph"]');
      if(!sec) return false;
      const b=[...sec.querySelectorAll('button')]
        .find(x=>x.textContent.includes('·'));
      if(!b) return false; b.click(); return true;})()`);
    const detail = await cdp.waitFor(
      "(()=>{const a=document.querySelector('[aria-label=\"Detail node\"]');"
      + "if(!a) return false; const t=a.innerText;"
      + "return t.length>60 && !/Memuat/.test(t);})()", 20000);
    record('klik node → panel detail memuat data nyata', detail && clicked,
      await cdp.eval("(()=>{const a=document.querySelector('[aria-label=\"Detail node\"]');return a?a.innerText.split('\\n').slice(0,3).join(' / '):'-'})()"));
    const shot3 = await screenshot(cdp, '03-node-detail.png');

    // --- 4. pertanyaan tanpa entitas graph → empty state -----------------
    await cdp.eval(`(()=>{
      const ta=document.querySelector('textarea[aria-label="Pertanyaan"]');
      const set=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
      set.call(ta,'qwertyuiop asdfghjkl zxcvbnm987');
      ta.dispatchEvent(new Event('input',{bubbles:true}));
      return true;})()`);
    await sleep(300);
    await cdp.eval(`(()=>{const b=[...document.querySelectorAll('button')]
      .find(x=>x.textContent.trim()==='Kirim' && !x.disabled);
      if(b) b.click(); return true;})()`);
    const second = await cdp.waitFor(
      "(()=>{const t=document.body.innerText;"
      + "return t.includes('Tidak ada graph') && "
      + "(/Hanya vektor/.test(t) || /Tidak ada evidence/.test(t));})()",
      120000, 500);
    record('pertanyaan tanpa graph → empty state + status jujur', second,
      await cdp.eval("(()=>{const m=document.body.innerText.match(/Hanya vektor|Tidak ada evidence/);return m?m[0]:'?'})()"));
    const shot4 = await screenshot(cdp, '04-no-graph-state.png');

    // --- 5. responsif (layar sempit → tab) -------------------------------
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: 800, height: 900, deviceScaleFactor: 1, mobile: false,
    });
    await sleep(800);
    const hasTabs = await cdp.waitFor(
      'document.querySelectorAll(\'[role="tab"]\').length>=2', 8000);
    record('layout sempit → tab Chat/Graph muncul', hasTabs,
      'role=tab tersedia @800px');
    await cdp.eval(`(()=>{const t=[...document.querySelectorAll('[role="tab"]')]
      .find(x=>x.textContent.trim()==='Graph'); if(t) t.click(); return !!t;})()`);
    await sleep(500);
    const graphTabVisible = await cdp.eval(
      "document.body.innerText.includes('Knowledge Graph')");
    record('tab Graph menampilkan panel graph', graphTabVisible,
      'panel graph terlihat @800px');
    const shot5 = await screenshot(cdp, '05-mobile-graph-tab.png');

    // --- 6. kesehatan konsol --------------------------------------------
    record('tanpa exception JS di konsol', cdp.exceptions.length === 0,
      cdp.exceptions.slice(0, 3).join(' | ') || 'bersih');
    record('tanpa error konsol', cdp.consoleErrors.length === 0,
      cdp.consoleErrors.slice(0, 3).join(' | ') || 'bersih');

    ws.close();
  } finally {
    proc.kill();
  }

  const failed = results.filter((r) => !r.ok);
  console.log('\n=== RINGKASAN BROWSER TEST ===');
  console.log(JSON.stringify({
    total: results.length,
    passed: results.length - failed.length,
    failed: failed.length,
    screenshots: fs.readdirSync(SHOT_DIR).filter((f) => f.endsWith('.png')),
    results,
  }, null, 2));
  process.exit(failed.length ? 1 : 0);
}

main().catch((e) => {
  console.error('ERROR:', e && e.stack || e);
  process.exit(2);
});
