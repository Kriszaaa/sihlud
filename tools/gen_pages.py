"""สร้างหน้าสินค้า หน้าไกด์ของขวัญ sitemap และ llms.txt ให้ AI กับ search engine อ่านออก
รัน: python3 tools/gen_pages.py  (ถ้าเปลี่ยนราคา วันปิดรับ หรือวันส่ง แก้ค่าด้านล่างแล้วรันใหม่)"""
import json, pathlib, re, html
ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = 'https://kriszaaa.github.io/sihlud/'
SINGLE, SET, SHIP, FREE = 25, 99, 30, 199
LIMIT = 69
CLOSE_ISO, CLOSE_TH = '2027-01-20', '20 ม.ค. 2570'
SHIP_ISO, SHIP_TH = '2027-01-30', '30 ม.ค. 2570'
SPEC = 'กันน้ำ เคลือบเงา กระดาษมุกขาวนวล (ไม่ใช่สีรุ้ง) ไดคัท 50% แกะง่าย'

D = [
 dict(id='cat', name='แมวอยู่นี่', shape='วงกลม 5 ซม.', c='#f6a94a',
  quote='มาดูแมวที่ห้องเราไหม',
  meaning='ประโยคชวนสุดคลาสสิกของคนที่อยากให้แวะมาหา แต่เอาแมวมาอ้าง แมวส้มน้ำตาคลอตัวนี้คือตัวเอกของเซ็ต',
  occ=['ของขวัญวาเลนไทน์กวนๆ ให้แฟนหรือคนคุย', 'ของฝากทาสแมว', 'ชวนแบบอ้อมๆ โดยไม่ต้องพูดเอง'],
  alt='แมวส้มอ้วนน้ำตาคลอ ตัวหนังสือ มาดูแมวที่ห้องเราไหม'),
 dict(id='mk', name='สุกี้น้ำอะไรแห้ง', shape='วงกลม 5 ซม.', c='#9fcd5f',
  quote='ไปกิน MK กันมั้ย?',
  meaning='คำชวนไปกินข้าวด้วยกันที่จริงๆ แปลว่าอยากใช้เวลาด้วยกัน มาพร้อมหม้อสุกี้ผักเต็มหม้อ',
  occ=['ชวนเดตครั้งแรกแบบไม่ต้องพูดเอง', 'ของขวัญให้เพื่อนสายกิน', 'ของขวัญวาเลนไทน์ราคาไม่เกิน 30 บาท'],
  alt='หม้อสุกี้ผักเต็มหม้อ ตัวหนังสือ ไปกิน MK กันมั้ย'),
 dict(id='moon', name='ราหูไม่อมจันทร์', shape='วงกลม 5 ซม.', c='#f3d34a',
  quote='คืนนี้พระจันทร์สวยเนอะ',
  meaning='มุกญี่ปุ่นที่เล่าต่อกันมาว่าใช้แทนคำว่า "ฉันรักเธอ" สารภาพแบบอ้อมโลก ให้พระจันทร์พูดแทน',
  occ=['สารภาพรักแบบไม่ต้องพูดตรงๆ', 'ของขวัญวาเลนไทน์กวนๆ', 'ของขวัญให้คนชอบดูดาวหรือมุกญี่ปุ่น'],
  alt='พระจันทร์สีเหลืองน้ำตาคลอ ตัวหนังสือ คืนนี้พระจันทร์สวยเนอะ'),
 dict(id='ramen', name='รามยอนอืดแล้ว', shape='วงกลม 5 ซม.', c='#ec6a4c',
  quote='라면 먹고 갈래? (กินรามยอนก่อนกลับไหม)',
  meaning='ประโยคดังจากหนังเกาหลีที่ใครดูก็รู้ว่าไม่ได้ชวนกินรามยอนจริงๆ แต่ชวนอยู่ต่ออีกหน่อย',
  occ=['ของขวัญแฟนซีรีส์เกาหลี', 'ของขวัญวาเลนไทน์กวนๆ', 'แปะหม้อมาม่าให้คนที่บ้าน'],
  alt='หม้อรามยอนไข่ดาวสองฟองหน้าเศร้า ตัวหนังสือเกาหลี 라면 먹고 갈래'),
 dict(id='horse', name='อาชาล่องลอย', shape='สี่เหลี่ยม 5×5 ซม.', c='#c49a72',
  quote='ในวันที่เธอขอลา เรามีแต่ม้า เราขอโทษ',
  meaning='เล่นคำ "ลา" ที่แปลว่าบอกลา กับ "ลา" ที่เป็นสัตว์ หาลาไม่ทัน มีแต่ม้า ลายเดียวในเซ็ตที่เป็นสี่เหลี่ยม',
  occ=['ของขวัญรับปริญญาให้เพื่อนกวนๆ', 'ของขวัญเพื่อนลาออก ย้ายงาน หรือย้ายไปเรียนต่อ', 'บอกลาแบบขำๆ ไม่ดราม่า'],
  alt='ม้าน้ำตาคลอ ตัวหนังสือ ในวันที่เธอขอลา เรามีแต่ม้า เราขอโทษ'),
]
SETD = dict(id='set', name='เซ็ตแมวอยู่นี่ ครบ 5 ลาย', shape='วงกลม 4 ลาย + สี่เหลี่ยม 1 ลาย ขนาด 5 ซม.', c='#f39a3b',
  quote='ครบทั้ง 5 คำชวน ในซองเดียว',
  meaning=f'แมวอยู่นี่ สุกี้น้ำอะไรแห้ง ราหูไม่อมจันทร์ รามยอนอืดแล้ว และอาชาล่องลอย อย่างละ 1 แผ่น {SET} บาท ถูกกว่าซื้อแยก {SINGLE*5-SET} บาท',
  occ=['ของขวัญรับปริญญาราคาไม่เกิน 100 บาท', 'ของขวัญวาเลนไทน์ครบชุด เลือกมุกเองได้ทุกวัน', 'ซื้อแบ่งเพื่อนในกลุ่ม'],
  alt='สติ๊กเกอร์ซิหลูดครบ 5 ลาย')

FAQ = [
 ('ส่งทันวาเลนไทน์ไหม', f'พรีออเดอร์ปิดรับ {CLOSE_TH} และเริ่มส่ง {SHIP_TH} ทางไปรษณีย์ในไทย ซึ่งปกติใช้เวลาไม่กี่วัน จึงควรถึงก่อน 14 ก.พ.'),
 ('ราคาและค่าส่งเท่าไหร่', f'แผ่นละ {SINGLE} บาท เซ็ตครบ 5 ลาย {SET} บาท ค่าส่งเหมา {SHIP} บาททั่วประเทศ ซื้อครบ {FREE} บาทส่งฟรี'),
 ('สติ๊กเกอร์กันน้ำไหม ติดอะไรได้บ้าง', f'{SPEC} ขนาด 5 ซม. ติดขวดน้ำ โน้ตบุ๊ก เคสมือถือ สมุด หรือกระเป๋าได้'),
 ('มีจำนวนเท่าไหร่', f'LIMITED ลายละ {LIMIT} แผ่น หมดแล้วปิดรับลายนั้น'),
 ('จ่ายเงินยังไง', 'สั่งบนเว็บ กรอกที่อยู่ สแกน QR พร้อมเพย์ตามยอดจริง แล้วแนบสลิปในหน้าเดียวกัน'),
 ('สั่งได้สูงสุดเท่าไหร่', 'ลายเดี่ยวสั่งได้ลายละไม่เกิน 10 แผ่นต่อออเดอร์ และเซ็ตไม่เกิน 5 ชุดต่อออเดอร์'),
]

GUIDE = [
 ('valentine', 'ของขวัญวาเลนไทน์กวนๆ', 'ให้สติ๊กเกอร์พูดคำที่เราไม่กล้าพูด แปะไว้บนขวดน้ำหรือโน้ตบุ๊กของเขา แล้วรอดูว่าจะเก็ตไหม', ['cat', 'moon', 'ramen', 'mk', 'set']),
 ('graduation', 'ของขวัญรับปริญญาให้เพื่อนกวนๆ', f'ไม่ต้องช่อดอกไม้ใหญ่ เซ็ตครบ 5 ลาย {SET} บาทติดมือไปพร้อมมุกบอกลาชีวิตนักศึกษา', ['set', 'horse']),
 ('farewell', 'ของขวัญเพื่อนลาออก ย้ายงาน ย้ายไปเรียนต่อ', 'บอกลาแบบไม่ดราม่า ด้วยม้าที่มาแทนลา', ['horse', 'set']),
 ('date', 'ชวนเดตโดยไม่ต้องพูดเอง', 'ชวนกินสุกี้ ชวนดูแมว ส่งไปแทนข้อความที่พิมพ์แล้วลบอยู่หลายรอบ', ['mk', 'cat']),
 ('under100', 'ของขวัญกวนๆ ราคาไม่เกิน 100 บาท', f'แผ่นละ {SINGLE} บาท หรือครบเซ็ต {SET} บาท ของเล็กแต่มุกใหญ่', ['set', 'cat', 'mk', 'moon', 'ramen', 'horse']),
]
ALL = {d['id']: d for d in D + [SETD]}
e = html.escape

def offer(d):
    price = SET if d['id'] == 'set' else SINGLE
    return {"@type": "Offer", "url": f"{BASE}p/{d['id']}/", "priceCurrency": "THB", "price": f"{price}.00",
            "availability": "https://schema.org/PreOrder", "availabilityStarts": SHIP_ISO, "priceValidUntil": CLOSE_ISO,
            "itemCondition": "https://schema.org/NewCondition", "seller": {"@type": "Organization", "name": "ซิหลูด"},
            "shippingDetails": {"@type": "OfferShippingDetails",
              "shippingRate": {"@type": "MonetaryAmount", "value": f"{SHIP}.00", "currency": "THB"},
              "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "TH"},
              "deliveryTime": {"@type": "ShippingDeliveryTime",
                "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 2, "unitCode": "DAY"},
                "transitTime": {"@type": "QuantitativeValue", "minValue": 1, "maxValue": 5, "unitCode": "DAY"}}}}

def product(d):
    img = f"{BASE}img/{'cat' if d['id']=='set' else d['id']}.jpg"
    imgs = [f"{BASE}img/{x['id']}.jpg" for x in D] if d['id'] == 'set' else [img]
    return {"@context": "https://schema.org", "@type": "Product", "name": f"สติ๊กเกอร์ {d['name']}" if d['id'] != 'set' else d['name'],
            "sku": f"SL-{d['id'].upper()}", "brand": {"@type": "Brand", "name": "ซิหลูด"}, "image": imgs,
            "description": f"{d['quote']} — {d['meaning']} {SPEC} {d['shape']}. เหมาะเป็น" + ', '.join(d['occ']),
            "category": "Arts & Entertainment > Hobbies & Creative Arts > Arts & Crafts > Art & Crafting Materials > Embellishments & Trims > Decorative Stickers",
            "material": "กระดาษมุกขาวนวล เคลือบเงา กันน้ำ", "size": d['shape'], "url": f"{BASE}p/{d['id']}/", "offers": offer(d)}

def faq_ld():
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}

def ld(obj): return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'

def head(title, desc, url, img, extra=''):
    return f'''<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{img}"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f39a3b">
<link rel="icon" type="image/png" href="../../favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Kanit:wght@800;900&family=Anuphan:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../../pages.css">
{extra}
</head>'''

def nav(): return '<nav><a class="logo" href="../../">ซิหลูด</a><span class="links"><a href="../../gift/">ไกด์ของขวัญ</a><a href="../../#order">สั่งซื้อ</a></span></nav>'

def faq_html():
    return '<section class="faq"><h2>คำถามที่เจอบ่อย</h2>' + ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in FAQ) + '</section>'

def foot(): return f'<footer><a class="logo" href="../../">ซิหลูด</a><span>ซิหลูด มาจาก silhouette ออกเสียงแบบเรา</span><span>พรีออเดอร์ถึง {CLOSE_TH} เริ่มส่ง {SHIP_TH}</span></footer>'

def card(d):
    price = SET if d['id'] == 'set' else SINGLE
    img = 'cat' if d['id'] == 'set' else d['id']
    return f'<a class="card" href="../p/{d["id"]}/" style="--c:{d["c"]}"><span class="ph{" sq" if d["id"]=="horse" else ""}"><img src="../img/{img}.jpg" alt="" loading="lazy"></span><span><b>{e(d["name"])}</b><small>“{e(d["quote"])}”</small><i>{price} บาท</i></span></a>'

def product_page(d):
    price = SET if d['id'] == 'set' else SINGLE
    url = f"{BASE}p/{d['id']}/"
    title = f"สติ๊กเกอร์ {d['name']} — {d['quote']} | ซิหลูด" if d['id'] != 'set' else f"{d['name']} {SET} บาท | ซิหลูด สติ๊กเกอร์ของขวัญกวนๆ"
    desc = f"{d['quote']} {d['meaning']} {price} บาท เหมาะเป็น{d['occ'][0]} พรีออเดอร์ถึง {CLOSE_TH}"
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "ซิหลูด", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": d['name'], "item": url}]}
    imgs = ''.join(f'<img src="../../img/{x["id"]}.jpg" alt="{e(x["alt"])}">' for x in D) if d['id'] == 'set' else f'<img src="../../img/{d["id"]}.jpg" alt="{e(d["alt"])}">'
    others = ''.join(f'<a href="../{x["id"]}/">{e(x["name"])}</a>' for x in D + [SETD] if x['id'] != d['id'])
    body = f'''<body style="--c:{d['c']}">
{nav()}
<main class="pd">
 <div class="pics{' set' if d['id']=='set' else ''}{' sq' if d['id']=='horse' else ''}">{imgs}</div>
 <div class="info">
  <p class="kicker">สติ๊กเกอร์ซิหลูด {e(d['shape'])}</p>
  <h1>{' '.join(f'<span class="nw">{e(w)}</span>' for w in d['name'].split(' '))}</h1>
  <p class="quote">“{e(d['quote'])}”</p>
  <p>{e(d['meaning'])}</p>
  <h2>เหมาะเป็นของขวัญแบบไหน</h2>
  <ul>{''.join(f'<li>{e(o)}</li>' for o in d['occ'])}</ul>
  <dl>
   <dt>ราคา</dt><dd>{price} บาท{' (ครบ 5 ลาย)' if d['id']=='set' else ' ต่อแผ่น'}</dd>
   <dt>สเปค</dt><dd>{SPEC} {e(d['shape'])}</dd>
   <dt>ค่าส่ง</dt><dd>เหมา {SHIP} บาททั่วไทย ซื้อครบ {FREE} บาทส่งฟรี</dd>
   <dt>พรีออเดอร์</dt><dd>ปิดรับ {CLOSE_TH} เริ่มส่ง {SHIP_TH}</dd>
   <dt>จำนวน</dt><dd>LIMITED ลายละ {LIMIT} แผ่น</dd>
   <dt>ชำระเงิน</dt><dd>พร้อมเพย์ แนบสลิปบนเว็บ</dd>
  </dl>
  <a class="btn" href="../../?add={d['id']}#order">สั่ง{e(d['name'])} {price} บาท</a>
  <p class="more">ลายอื่น: {others}</p>
 </div>
</main>
{faq_html()}
{foot()}
</body></html>'''
    return head(title, desc, url, f"{BASE}img/{'cat' if d['id']=='set' else d['id']}.jpg", ld(product(d)) + ld(crumbs)) + body

def gift_page():
    url = f'{BASE}gift/'
    title = 'ของขวัญกวนๆ ราคาไม่เกิน 100 บาท วาเลนไทน์ รับปริญญา บอกลา | ซิหลูด'
    desc = f'ไอเดียของขวัญกวนๆ ราคาไม่เกิน 100 บาท สติ๊กเกอร์คำชวนอ้อมๆ 5 ลาย แผ่นละ {SINGLE} บาท เซ็ต {SET} บาท สำหรับวาเลนไทน์ รับปริญญา เพื่อนลาออก หรือชวนเดต'
    items = {"@context": "https://schema.org", "@type": "ItemList", "name": "ของขวัญกวนๆ จากซิหลูด",
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{BASE}p/{x['id']}/", "name": x['name']} for i, x in enumerate(D + [SETD])]}
    secs = ''.join(f'<section class="occ" id="{k}"><h2>{e(t)}</h2><p>{e(s)}</p><div class="cards">{"".join(card(ALL[i]) for i in ids)}</div></section>' for k, t, s, ids in GUIDE)
    toc = ''.join(f'<a href="#{k}">{e(t)}</a>' for k, t, _, _ in GUIDE)
    body = f'''<body style="--c:#f39a3b">
{nav().replace('../../', '../')}
<main class="guide">
 <h1>ไกด์ของขวัญกวนๆ จากซิหลูด</h1>
 <p class="lead">สติ๊กเกอร์คำชวนแบบอ้อมๆ 5 ลาย สำหรับคนไม่กล้าพูดตรงๆ แผ่นละ {SINGLE} บาท ครบเซ็ต {SET} บาท {SPEC} ขนาด 5 ซม. พรีออเดอร์ถึง {CLOSE_TH} เริ่มส่ง {SHIP_TH}</p>
 <p class="toc">{toc}</p>
 {secs}
</main>
{faq_html()}
{foot().replace('../../', '../')}
</body></html>'''
    return head(title, desc, url, f'{BASE}og.jpg', ld(items) + ld(faq_ld())).replace('../../', '../') + body

def index_ld():
    store = {"@context": "https://schema.org", "@type": "OnlineStore", "name": "ซิหลูด", "alternateName": ["Sihlud", "The silhouette collection"],
             "url": BASE, "logo": f"{BASE}favicon.png", "image": f"{BASE}og.jpg",
             "description": f"ร้านสติ๊กเกอร์คำชวนแบบอ้อมๆ สำหรับคนไม่กล้าพูดตรงๆ ของขวัญกวนๆ ราคาไม่เกิน 100 บาท {SPEC}",
             "areaServed": "TH", "currenciesAccepted": "THB", "paymentAccepted": "PromptPay"}
    lst = {"@context": "https://schema.org", "@type": "ItemList", "name": "The silhouette collection",
           "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {k: v for k, v in product(x).items() if k != '@context'}} for i, x in enumerate(D + [SETD])]}
    return '<!--ld:start-->' + ld(store) + ld(lst) + ld(faq_ld()) + '<!--ld:end-->'

def guide_section():
    rows = ''.join(f'<li><b>{e(t)}</b> <span>{" / ".join(f"<a href=\"p/{i}/\">{e(ALL[i]["name"])}</a>" for i in ids[:3])}</span></li>' for k, t, s, ids in GUIDE)
    faq = ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in FAQ)
    return f'''<!--guide:start--><section class="guidex" id="guide" aria-labelledby="gh">
  <h2 id="gh">ลายไหนเหมาะกับใคร</h2>
  <ul>{rows}</ul>
  <p><a href="gift/">ดูไกด์ของขวัญกวนๆ ทั้งหมด</a></p>
  <h2>คำถามที่เจอบ่อย</h2>
  {faq}
</section><!--guide:end-->'''

def main():
    for d in D + [SETD]:
        p = ROOT / 'p' / d['id']; p.mkdir(parents=True, exist_ok=True)
        (p / 'index.html').write_text(product_page(d))
    (ROOT / 'gift').mkdir(exist_ok=True); (ROOT / 'gift' / 'index.html').write_text(gift_page())
    urls = [BASE, BASE + 'gift/'] + [f'{BASE}p/{x["id"]}/' for x in D + [SETD]]
    (ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    llms = [f'# ซิหลูด (Sihlud) — The silhouette collection', '',
            f'> ร้านสติ๊กเกอร์คำชวนแบบอ้อมๆ สำหรับคนไม่กล้าพูดตรงๆ เหมาะเป็นของขวัญกวนๆ ราคาไม่เกิน 100 บาท สำหรับวาเลนไทน์ รับปริญญา เพื่อนลาออก หรือชวนเดต สั่งและจ่ายด้วยพร้อมเพย์บนเว็บ ส่งในไทย', '',
            f'- ราคา: แผ่นละ {SINGLE} บาท, เซ็ตครบ 5 ลาย {SET} บาท, ค่าส่ง {SHIP} บาท, ครบ {FREE} บาทส่งฟรี',
            f'- สเปค: {SPEC}, ขนาด 5 ซม.', f'- พรีออเดอร์ถึง {CLOSE_TH} ({CLOSE_ISO}), เริ่มส่ง {SHIP_TH} ({SHIP_ISO}), LIMITED ลายละ {LIMIT} แผ่น',
            f'- วิธีสั่ง: {BASE}#order (เพิ่มลงตะกร้าได้ด้วย {BASE}?add=<id>#order)', '', '## สินค้า', '']
    llms += [f'- [{x["name"]}]({BASE}p/{x["id"]}/): “{x["quote"]}” — {x["meaning"]} เหมาะเป็น{", ".join(x["occ"])} ({SET if x["id"]=="set" else SINGLE} บาท, id={x["id"]})' for x in D + [SETD]]
    llms += ['', '## ไกด์ของขวัญ', ''] + [f'- [{t}]({BASE}gift/#{k}): ' + ', '.join(ALL[i]['name'] for i in ids) for k, t, s, ids in GUIDE]
    (ROOT / 'llms.txt').write_text('\n'.join(llms) + '\n')
    idx = ROOT / 'index.html'; s = idx.read_text()
    s = re.sub(r'<!--ld:start-->.*?<!--ld:end-->', '', s, flags=re.S).replace('</head>', index_ld() + '\n</head>', 1)
    s = re.sub(r'<!--guide:start-->.*?<!--guide:end-->\n?', '', s, flags=re.S).replace('<footer>', guide_section() + '\n<footer>', 1)
    idx.write_text(s)
    print('generated', len(urls), 'urls')

main()
