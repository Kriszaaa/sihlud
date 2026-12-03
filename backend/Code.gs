/**
 * ซิหลูด — หลังบ้านรับออเดอร์ (Google Apps Script ผูกกับ Google Sheet)
 *
 * ชีต Orders  : ออเดอร์ทั้งหมด แก้ "สถานะ" และ "เลขพัสดุ" ได้ในชีตเลย
 * ชีต Stock   : จำนวนคงเหลือของแต่ละลาย (เซ็ต 1 ชุด = ใช้ทุกลายอย่างละ 1 ใบ)
 * ชีต Config  : เลขพร้อมเพย์, อีเมลแจ้งเตือน, วันปิดรับพรีออเดอร์, วันเริ่มส่ง
 *
 * ครั้งแรก: รันฟังก์ชัน setup() หนึ่งครั้ง แล้ว Deploy เป็น Web app (ดู README)
 */

const PRICE = { single: 25, set: 99, ship: 30, freeFrom: 199 };
const DESIGNS = [
  { id: 'cat', name: 'แมวอยู่นี่' },
  { id: 'mk', name: 'สุกี้น้ำอะไรแห้ง' },
  { id: 'moon', name: 'ราหูไม่อมจันทร์' },
  { id: 'ramen', name: 'รามยอนอืดแล้ว' },
  { id: 'horse', name: 'อาชาล่องลอย' },
];
const SET_NAME = 'เซ็ตแมวอยู่นี่';
const STATUS = ['รอตรวจสลิป', 'จ่ายแล้ว', 'ส่งแล้ว', 'ยกเลิก'];
const CANCELLED = 'ยกเลิก';
const HEAD = ['เลขออเดอร์', 'เวลา', 'สถานะ', 'เลขพัสดุ', 'ชื่อผู้รับ', 'เบอร์', 'IG/LINE', 'ที่อยู่',
  'รหัสไปรษณีย์', 'ฝากบอกร้าน', 'รายการ', 'ค่าสติ๊กเกอร์', 'ค่าส่ง', 'ยอดรวม', 'สลิป', 'items_json', 'คืนสต็อกแล้ว'];
const COL = Object.fromEntries(HEAD.map((h, i) => [h, i + 1]));
const MAX_QTY = 99;
const MAX_SLIP_BYTES = 1.5 * 1024 * 1024; // หน้าเว็บย่อรูปเหลือราว 200KB อยู่แล้ว
const TZ = 'Asia/Bangkok';
const DEFAULT_STOCK = 50;
const CONFIG_DEFAULTS = [
  ['promptpay', '0812345678'],
  ['notify_email', ''],
  ['preorder_close', '2027-01-20 23:59'], // ปีค.ศ. เวลาไทย หลังจากนี้เว็บไม่รับออเดอร์
  ['ship_date', '2027-01-30'],           // ปีค.ศ. วันเริ่มจัดส่ง แสดงบนเว็บและในอีเมล
  ['accepting', 'yes'],                  // no = ปิดรับออเดอร์ชั่วคราว (เช่น ตอนโดนยิงออเดอร์ปลอม)
  ['max_sets_per_order', '5'],           // เซ็ตต่อออเดอร์
  ['max_per_design', '10'],              // ลายเดี่ยวต่อออเดอร์ ต่อลาย
  ['max_pending_per_phone', '2'],        // ออเดอร์ "รอตรวจสลิป" ที่เบอร์เดียวกันค้างได้
  ['max_orders_per_day', '60'],          // ออเดอร์ทั้งร้านต่อวัน
];

/* ---------- ติดตั้งครั้งแรก ---------- */
function setup() {
  const ss = SpreadsheetApp.getActive();

  const orders = ss.getSheetByName('Orders') || ss.insertSheet('Orders');
  orders.getRange(1, 1, 1, HEAD.length).setValues([HEAD]).setFontWeight('bold');
  orders.setFrozenRows(1);
  const rule = SpreadsheetApp.newDataValidation().requireValueInList(STATUS, true).build();
  orders.getRange(2, COL['สถานะ'], orders.getMaxRows() - 1, 1).setDataValidation(rule);
  orders.getRange(2, COL['เบอร์'], orders.getMaxRows() - 1, 1).setNumberFormat('@');
  orders.getRange(2, COL['รหัสไปรษณีย์'], orders.getMaxRows() - 1, 1).setNumberFormat('@');
  orders.hideColumns(COL['items_json']);

  const stock = ss.getSheetByName('Stock') || ss.insertSheet('Stock');
  if (stock.getLastRow() < 2) {
    stock.getRange(1, 1, 1, 3).setValues([['id', 'ลาย', 'เหลือ (ใบ)']]).setFontWeight('bold');
    stock.getRange(2, 1, DESIGNS.length, 3).setValues(DESIGNS.map(d => [d.id, d.name, DEFAULT_STOCK]));
  }

  const config = ss.getSheetByName('Config') || ss.insertSheet('Config');
  config.getRange('B:B').setNumberFormat('@');
  if (config.getLastRow() < 1) config.getRange(1, 1, 1, 2).setValues([['key', 'value']]).setFontWeight('bold');
  const have = readConfig();
  CONFIG_DEFAULTS.forEach(([k, v]) => {
    if (k in have) return;
    if (k === 'notify_email') v = Session.getEffectiveUser().getEmail();
    config.appendRow([k, "'" + v]); // ' นำหน้า = เก็บเป็นข้อความ ชีตจะได้ไม่ตัดเลข 0 หน้าเบอร์
  });

  ensureSlipFolder();
  const def = ss.getSheetByName('Sheet1') || ss.getSheetByName('ชีต1');
  if (def && ss.getSheets().length > 1 && def.getLastRow() === 0) ss.deleteSheet(def);
}

/* ---------- หน้าเว็บถามราคา/สต็อก/พร้อมเพย์ ---------- */
function doGet(e) {
  // หน้าเว็บถามสถานะออเดอร์ที่ส่งไปแล้ว (ตอนเน็ตหลุดหรือรอนาน) ด้วยรหัสที่หน้าเว็บสุ่มไว้
  const key = cleanKey(e && e.parameter && e.parameter.order);
  if (key) {
    const hit = CacheService.getScriptCache().get('o:' + key);
    return json(hit ? Object.assign({ ok: true, found: true }, JSON.parse(hit)) : { ok: true, found: false });
  }
  const cfg = readConfig();
  return json({ ok: true, promptpay: normalizePromptPay(cfg.promptpay), stock: readStock().left, price: PRICE,
    preorder: preorder(cfg), accepting: isAccepting(cfg), limits: limitsOf(cfg) });
}

/* ---------- รับออเดอร์ ---------- */
function doPost(e) {
  try {
    const body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    if (body.website) return json({ ok: true, id: 'SL-000000-0000', total: 0 }); // กับดักบอท
    const cfg = readConfig();
    if (!preorder(cfg).open) throw fail('closed', 'ปิดรับพรีออเดอร์แล้ว ขอบคุณที่สนใจนะ');
    if (!isAccepting(cfg)) throw fail('paused', 'ร้านปิดรับออเดอร์ชั่วคราว ลองใหม่อีกทีนะ');
    const lim = limitsOf(cfg);

    const items = cleanItems(body.items);
    if (items.set > lim.maxSets) throw fail('too_many', `สั่งได้ไม่เกิน ${lim.maxSets} เซ็ตต่อออเดอร์`);
    const over = DESIGNS.filter(d => items[d.id] > lim.maxPerDesign);
    if (over.length) throw fail('too_many', `ลายเดี่ยวสั่งได้ไม่เกินลายละ ${lim.maxPerDesign} ใบต่อออเดอร์`);
    const t = totals(items);
    if (!t.sub) throw fail('empty_cart', 'ตะกร้ายังว่าง เลือกลายก่อนนะ');
    const c = cleanCustomer(body.customer || {});
    const slip = cleanSlip(body.slip);

    const key = cleanKey(body.key);
    const cache = CacheService.getScriptCache();
    const lock = LockService.getScriptLock();
    lock.waitLock(20000);
    let id;
    try {
      // ส่งซ้ำด้วยรหัสเดิม (เน็ตหลุด/กดซ้ำ) = คืนออเดอร์เดิม ไม่สร้างใหม่ ไม่ตัดสต็อกซ้ำ
      const seen = key && cache.get('o:' + key);
      if (seen) return json(Object.assign({ ok: true, repeat: true }, JSON.parse(seen)));
      const recent = recentOrders();
      if (recent.today >= lim.maxPerDay) throw fail('daily_cap', 'วันนี้รับออเดอร์ครบแล้ว พรุ่งนี้มาใหม่นะ');
      if ((recent.pendingByPhone[c.phone] || 0) >= lim.maxPendingPerPhone) {
        throw fail('too_many_pending', 'เบอร์นี้มีออเดอร์รอตรวจสลิปอยู่แล้ว รอร้านเช็กก่อน หรือทักร้านได้เลย');
      }
      const st = readStock();
      const need = needOf(items);
      const short = DESIGNS.filter(d => need[d.id] > st.left[d.id]);
      if (short.length) {
        return json({
          ok: false, error: 'out_of_stock', stock: st.left,
          message: short.map(d => `${d.name} เหลือ ${st.left[d.id]} ใบ`).join(', ') + ' ลองลดจำนวนลงนะ',
        });
      }
      DESIGNS.forEach(d => st.range(d.id).setValue(st.left[d.id] - need[d.id]));

      id = nextOrderId();
      // ใช้ Drive API (Advanced Service) เพราะรองรับสิทธิ์แบบแคบ drive.file ที่เห็นได้แค่ไฟล์ที่สคริปต์สร้างเอง
      const file = Drive.Files.create({ name: `${id}.${slip.ext}`, parents: [slipFolderId()] },
        Utilities.newBlob(slip.bytes, slip.mime, `${id}.${slip.ext}`), { fields: 'id,webViewLink' });

      sheet('Orders').appendRow([
        id, new Date(), STATUS[0], '', c.name, "'" + c.phone, c.contact, c.addr, "'" + c.zip, c.note,
        describe(items), t.sub, t.ship, t.total,
        `=HYPERLINK("${file.webViewLink}","ดูสลิป")`, JSON.stringify(items), '',
      ]);
      SpreadsheetApp.flush();
      if (key) cache.put('o:' + key, JSON.stringify({ id, total: t.total }), 21600);
    } finally {
      lock.releaseLock();
    }

    notify(id, c, items, t);
    return json({ ok: true, id, total: t.total });
  } catch (err) {
    if (err && err.code) return json({ ok: false, error: err.code, message: err.message });
    console.error(err);
    return json({ ok: false, error: 'server', message: 'ระบบขัดข้อง ลองกดส่งใหม่อีกครั้ง' });
  }
}

/* ---------- ยกเลิกออเดอร์แล้วคืนสต็อกให้อัตโนมัติ (ครั้งเดียวต่อออเดอร์) ---------- */
function onEdit(e) {
  const r = e && e.range;
  if (!r || r.getSheet().getName() !== 'Orders' || r.getRow() < 2) return;
  if (r.getColumn() !== COL['สถานะ'] || r.getNumRows() !== 1 || r.getValue() !== CANCELLED) return;
  const row = r.getRow();
  const sh = r.getSheet();
  if (sh.getRange(row, COL['คืนสต็อกแล้ว']).getValue()) return;
  const items = JSON.parse(sh.getRange(row, COL['items_json']).getValue() || '{}');
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const st = readStock();
    const need = needOf(cleanItems(items));
    DESIGNS.forEach(d => st.range(d.id).setValue(st.left[d.id] + need[d.id]));
    sh.getRange(row, COL['คืนสต็อกแล้ว']).setValue(new Date());
  } finally {
    lock.releaseLock();
  }
}

/* ---------- ราคา ---------- */
function cleanItems(raw) {
  const o = {};
  ['set'].concat(DESIGNS.map(d => d.id)).forEach(k => {
    const n = Math.floor(Number(raw && raw[k]) || 0);
    o[k] = Math.max(0, Math.min(MAX_QTY, n));
  });
  return o;
}
function totals(items) {
  const singles = DESIGNS.reduce((s, d) => s + items[d.id], 0);
  const sub = singles * PRICE.single + items.set * PRICE.set;
  const ship = sub === 0 || sub >= PRICE.freeFrom ? 0 : PRICE.ship;
  return { sub, ship, total: sub + ship };
}
function needOf(items) {
  return Object.fromEntries(DESIGNS.map(d => [d.id, items[d.id] + items.set]));
}
function describe(items) {
  const parts = DESIGNS.filter(d => items[d.id]).map(d => `${d.name} x${items[d.id]}`);
  if (items.set) parts.push(`${SET_NAME} x${items.set}`);
  return parts.join(', ');
}

/* ---------- ตรวจข้อมูลลูกค้า ---------- */
function cleanCustomer(c) {
  const s = (v, max) => safe(String(v == null ? '' : v).trim().slice(0, max));
  const o = {
    name: s(c.name, 80), phone: String(c.phone || '').replace(/[\s-]/g, ''), contact: s(c.contact, 80),
    addr: s(c.addr, 400), zip: String(c.zip || '').trim(), note: s(c.note, 200),
  };
  if (!o.name) throw fail('bad_input', 'ใส่ชื่อผู้รับด้วย');
  if (!/^0\d{8,9}$/.test(o.phone)) throw fail('bad_input', 'เบอร์โทรต้องเป็นตัวเลข 9-10 หลัก ขึ้นต้นด้วย 0');
  if (o.addr.length < 10) throw fail('bad_input', 'ที่อยู่สั้นไป ใส่บ้านเลขที่ ถนน ตำบล อำเภอ จังหวัดด้วย');
  if (!/^\d{5}$/.test(o.zip)) throw fail('bad_input', 'รหัสไปรษณีย์ต้องเป็นตัวเลข 5 หลัก');
  return o;
}
// กันสูตรแปลกๆ ที่ลูกค้าพิมพ์มา (เช่น =IMPORTXML) ไม่ให้ชีตรันเป็นสูตร
function safe(v) { return /^[=+\-@\t\r]/.test(v) ? "'" + v : v; }

function cleanSlip(slip) {
  const data = (slip && slip.data) || '';
  if (data.length > MAX_SLIP_BYTES * 1.4) throw fail('bad_slip', 'รูปสลิปใหญ่เกินไป ลองแคปหน้าจอแล้วแนบใหม่');
  const m = /^data:(image\/(jpeg|png|webp|heic|heif));base64,([A-Za-z0-9+/=]+)$/.exec(data);
  if (!m) throw fail('bad_slip', 'แนบสลิปเป็นไฟล์รูปภาพด้วยนะ');
  const bytes = Utilities.base64Decode(m[3]);
  if (bytes.length > MAX_SLIP_BYTES) throw fail('bad_slip', 'รูปสลิปใหญ่เกินไป ลองแคปหน้าจอแล้วแนบใหม่');
  const kind = imageKind(bytes);
  if (!kind) throw fail('bad_slip', 'ไฟล์นี้ไม่ใช่รูปภาพ แนบรูปสลิปใหม่อีกทีนะ');
  const mime = kind === 'jpg' ? 'image/jpeg' : 'image/' + kind;
  return { mime, ext: kind, bytes };
}
// ดูจากเนื้อไฟล์จริง ไม่เชื่อชนิดไฟล์ที่ฝั่งส่งบอกมา
function imageKind(bytes) {
  const b = i => (bytes[i] || 0) & 0xFF;
  const ascii = (from, len) => String.fromCharCode.apply(null, Array.from({ length: len }, (_, i) => b(from + i)));
  if (b(0) === 0xFF && b(1) === 0xD8 && b(2) === 0xFF) return 'jpg';
  if (b(0) === 0x89 && ascii(1, 3) === 'PNG') return 'png';
  if (ascii(0, 4) === 'RIFF' && ascii(8, 4) === 'WEBP') return 'webp';
  if (ascii(4, 4) === 'ftyp' && /^(heic|heix|hevc|mif1|msf1)$/.test(ascii(8, 4))) return 'heic';
  return null;
}

/* ---------- จำกัดออเดอร์ ---------- */
function isAccepting(cfg) { return !/^(no|false|0|ปิด)$/i.test(String(cfg.accepting == null ? 'yes' : cfg.accepting).trim()); }
function limitsOf(cfg) {
  const n = (v, d) => { const x = parseInt(v, 10); return isFinite(x) && x >= 0 ? x : d; };
  return {
    maxSets: n(cfg.max_sets_per_order, 5),
    maxPerDesign: n(cfg.max_per_design, 10),
    maxPendingPerPhone: n(cfg.max_pending_per_phone, 2),
    maxPerDay: n(cfg.max_orders_per_day, 60),
  };
}
// ออเดอร์วันนี้ (นับจากเลขออเดอร์ SL-yyMMdd-) และออเดอร์ที่ยังรอตรวจสลิปแยกตามเบอร์
function recentOrders() {
  const sh = sheet('Orders');
  const n = sh.getLastRow() - 1;
  const out = { today: 0, pendingByPhone: {} };
  if (n < 1) return out;
  const prefix = 'SL-' + Utilities.formatDate(new Date(), TZ, 'yyMMdd') + '-';
  sh.getRange(2, 1, n, COL['เบอร์']).getValues().forEach(r => {
    if (String(r[0]).indexOf(prefix) === 0) out.today++;
    if (r[COL['สถานะ'] - 1] === STATUS[0]) {
      const p = String(r[COL['เบอร์'] - 1]).replace(/\D/g, '');
      const phone = p.length === 9 ? '0' + p : p;
      out.pendingByPhone[phone] = (out.pendingByPhone[phone] || 0) + 1;
    }
  });
  return out;
}

/* ---------- ตัวช่วย ---------- */
function readStock() {
  const sh = sheet('Stock');
  const rows = sh.getRange(2, 1, Math.max(sh.getLastRow() - 1, 1), 3).getValues();
  const left = {}, at = {};
  rows.forEach((r, i) => { if (r[0]) { left[r[0]] = Number(r[2]) || 0; at[r[0]] = i + 2; } });
  DESIGNS.forEach(d => { if (!(d.id in left)) throw new Error('Stock sheet missing ' + d.id); });
  return { left, range: id => sh.getRange(at[id], 3) };
}
function readConfig() {
  const sh = sheet('Config');
  const o = {};
  sh.getRange(1, 1, Math.max(sh.getLastRow(), 1), 2).getValues()
    .forEach(r => { if (r[0]) o[String(r[0]).trim()] = typeof r[1] === 'string' ? r[1].trim().replace(/^'/, '') : r[1]; });
  return o;
}
// รับได้ทั้งข้อความ "2027-01-20 23:59" / "2027-01-30" (เวลาไทย) และค่าวันที่ที่ชีตแปลงให้เอง
function toDate(v, endOfDay) {
  if (Object.prototype.toString.call(v) === '[object Date]') return v;
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{1,2}):(\d{2}))?$/.exec(String(v || '').trim());
  if (!m) return null;
  const hh = m[4] ? m[4].padStart(2, '0') : (endOfDay ? '23' : '00'), mm = m[5] || (endOfDay ? '59' : '00');
  return new Date(`${m[1]}-${m[2]}-${m[3]}T${hh}:${mm}:00+07:00`);
}
function preorder(cfg) {
  const close = toDate(cfg.preorder_close, true), ship = toDate(cfg.ship_date, false);
  return {
    open: !close || Date.now() <= close.getTime(),
    closeAt: close ? close.toISOString() : null,
    shipDate: ship ? Utilities.formatDate(ship, TZ, 'yyyy-MM-dd') : null,
  };
}
function nextOrderId() {
  const props = PropertiesService.getScriptProperties();
  const n = Number(props.getProperty('SEQ') || 0) + 1;
  props.setProperty('SEQ', String(n));
  return 'SL-' + Utilities.formatDate(new Date(), TZ, 'yyMMdd') + '-' + String(n).padStart(4, '0');
}
// โฟลเดอร์เก็บสลิป: สร้างผ่าน Drive API เพื่อให้สิทธิ์แบบแคบ (drive.file) มองเห็น
// ถ้าโฟลเดอร์เดิมหาย ถูกลบ หรือสร้างด้วยวิธีที่สิทธิ์แคบมองไม่เห็น จะสร้างโฟลเดอร์ใหม่ให้
function ensureSlipFolder() {
  const props = PropertiesService.getScriptProperties();
  const id = props.getProperty('SLIP_FOLDER_ID');
  if (id) {
    try {
      if (!Drive.Files.get(id, { fields: 'id,trashed' }).trashed) return id;
    } catch (err) { /* มองไม่เห็น: สร้างใหม่ */ }
  }
  const folder = Drive.Files.create({ name: 'ซิหลูด สลิปออเดอร์', mimeType: 'application/vnd.google-apps.folder' }, null, { fields: 'id' });
  props.setProperty('SLIP_FOLDER_ID', folder.id);
  return folder.id;
}
function slipFolderId() {
  const id = PropertiesService.getScriptProperties().getProperty('SLIP_FOLDER_ID');
  if (!id) throw new Error('ยังไม่ได้รัน setup()');
  return id;
}
function notify(id, c, items, t) {
  const cfg = readConfig();
  const to = cfg.notify_email;
  if (!to) return;
  const ship = preorder(cfg).shipDate;
  try {
    MailApp.sendEmail(to, `ออเดอร์ใหม่ ${id} ยอด ${t.total} บาท`,
      `${describe(items)}\nยอดรวม ${t.total} บาท (ค่าส่ง ${t.ship})${ship ? '\nพรีออเดอร์ เริ่มส่ง ' + ship : ''}\n\n${c.name} ${c.phone} ${c.contact}\n${c.addr} ${c.zip}\n${c.note}\n\nเปิดชีต: ${SpreadsheetApp.getActive().getUrl()}`);
  } catch (err) {
    console.error('notify failed', err);
  }
}
function sheet(name) {
  const sh = SpreadsheetApp.getActive().getSheetByName(name);
  if (!sh) throw new Error('ไม่เจอชีต ' + name + ' — รัน setup() ก่อน');
  return sh;
}
// ชีตชอบแปลง 0812345678 เป็นตัวเลขแล้วตัด 0 หน้าทิ้ง: เติมคืนให้ (เบอร์มือถือ 10 หลัก / เลขบัตร 13 หลัก)
function normalizePromptPay(v) {
  const d = String(v == null ? '' : v).replace(/\D/g, '');
  return d.length === 9 ? '0' + d : d;
}
function cleanKey(v) { const k = String(v == null ? '' : v); return /^[A-Za-z0-9-]{8,64}$/.test(k) ? k : ''; }
function fail(code, message) { const e = new Error(message); e.code = code; return e; }
function json(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

/* ---------- เช็กว่าระบบพร้อม: รันจากหน้า Apps Script ได้ทุกเมื่อ ---------- */
function checkSetup() {
  const cfg = readConfig();
  const stock = readStock().left;
  const folder = Drive.Files.get(slipFolderId(), { fields: 'name' });
  const report = {
    orders: sheet('Orders').getLastRow() - 1,
    stock: stock,
    slipFolder: folder.name,
    promptpay: normalizePromptPay(cfg.promptpay),
    accepting: isAccepting(cfg),
    limits: limitsOf(cfg),
    notifyEmail: String(cfg.notify_email || ''),
    preorder: preorder(cfg),
  };
  console.log(JSON.stringify(report, null, 2));
  return report;
}
