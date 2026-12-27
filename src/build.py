"""Build Q Home site.
Outputs:
  site/                 bản deploy (GitHub/Netlify): index.html, cau-chuyen.html, assets/
  index.html            bản xem trước cho Artifact (trang chủ, không có khung <html>)
"""
import json, re, os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ['QH_ROOT'] = ROOT
sys.path.insert(0, os.path.join(ROOT, 'src'))
import content as CT
P = json.load(open(f'{ROOT}/src/parts.json', encoding='utf-8'))
P['badge'] = ''  # đã bỏ nhãn "Mockup · ảnh & giá tạm"
C = CT.load_content()
B = CT.normalize(C['branches'])
TIERS = CT.TIERS
esc = CT.esc

def dot(b): return f'<i class="dot" style="--d:{b["c"]}"></i>'
ARROW = '<svg><use href="#arrow"/></svg>'
HOME_URL = 'index.html'

# ---------------- shared chrome ----------------
SITE_URL = (os.environ.get('URL') or 'https://mottrainghiem.netlify.app').rstrip('/')
GA_ID = 'G-L86S7QWH19'
PAGE_PATH = {'home': '/', 'story': '/cau-chuyen', 'rooms': '/phong', 'faq': '/faq'}
def abs_url(src):
    if not src: return f'{SITE_URL}/assets/og-qhome.jpg'
    if src.startswith('http'): return src
    return SITE_URL + '/' + src.lstrip('/')
def price_range(b):
    vals = [v for _, row in b['rows'] for v in row if v]
    return f'{money(min(vals))}₫ – {money(max(vals))}₫' if vals else None
def lodging_ld(b):
    d = {'@type': 'LodgingBusiness', 'name': f'Q Home {b["name"]}', 'url': f'{SITE_URL}/{b["slug"]}',
         'telephone': '+84' + b['phone'][1:] if b['phone'].startswith('0') else b['phone'],
         'address': {'@type': 'PostalAddress', 'streetAddress': b['addr'], 'addressLocality': 'Thành phố Hồ Chí Minh', 'addressCountry': 'VN'},
         'image': abs_url((b['cover'] or {}).get('src')), 'hasMap': b['map'] if b['map'] != '#' else None,
         'openingHoursSpecification': {'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'], 'opens': '00:00', 'closes': '23:59'},
         'priceRange': price_range(b), 'description': b['desc'] or None,
         'amenityFeature': [{'@type': 'LocationFeatureSpecification', 'name': f, 'value': True} for f in b['feat']] or None,
         'brand': {'@type': 'Brand', 'name': 'Q Home Staycation'}}
    return {k: v for k, v in d.items() if v is not None}
def seo_ld(page):
    if page == 'home':
        data = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Organization', 'name': 'Q Home Staycation', 'url': SITE_URL + '/', 'logo': f'{SITE_URL}/assets/logo-512.png',
             'sameAs': [CT.FACEBOOK_URL, 'https://www.instagram.com/qhome.staycation/', 'https://www.tiktok.com/@qhome.staycation']},
            *[lodging_ld(b) for b in B]]}
    else:
        bi = next((i for i, b in enumerate(B) if b['slug'] == page), None)
        if bi is None: return ''
        data = dict({'@context': 'https://schema.org'}, **lodging_ld(B[bi]))
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'
GA_TAG = ('<script>(function(){var h=location.hostname;if(!/\\./.test(h)||/^(localhost|127\\.)/.test(h)||(/[?&]admin\\b/.test(location.search)&&window.parent!==window))return;'
          'var s=document.createElement("script");s.async=1;s.src="https://www.googletagmanager.com/gtag/js?id=' + GA_ID + '";document.head.appendChild(s);'
          'window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};gtag("js",new Date());gtag("config","' + GA_ID + '");})();</script>\n')

def head(title, desc, page='home', rooms_for=None, image=None):
    pj = json.dumps(C['pages'].get(page, {}), ensure_ascii=False).replace('</', '<\\/')
    url = SITE_URL + PAGE_PATH.get(page, '/' + page)
    img = image or f'{SITE_URL}/assets/og-qhome.jpg'
    extra = '<style id="qh-img">\n' + CT.image_css(B, rooms_for) + '</style>\n<script type="application/json" id="qh-content">' + pj + '</script>\n'
    extra = (f'<link rel="canonical" href="{url}">\n<meta property="og:type" content="website">\n<meta property="og:site_name" content="Q Home Staycation">\n'
             f'<meta property="og:locale" content="vi_VN">\n<meta property="og:title" content="{esc(title)}">\n<meta property="og:description" content="{esc(desc)}">\n'
             f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{img}">\n<meta name="twitter:card" content="summary_large_image">\n'
             + seo_ld(page) + GA_TAG + extra)
    return f'''<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" href="assets/fonts/1FTV-HF-Gesco.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500&display=swap">
<link rel="stylesheet" href="assets/style.css">
{extra}</head>
'''

def links(page):
    home = page == 'home'
    h = '' if home else HOME_URL
    return dict(
        brand='#top' if home else HOME_URL,
        story='cau-chuyen.html',
        rooms='phong.html', faq='faq.html', contact=f'{h}#lien-he', branches=f'{h}#chi-nhanh',
        cn=lambda i: f'{B[i]["slug"]}.html')

def header(page, bi=None):
    L = links(page)
    cur = ' aria-current="page"' if page == 'story' else ''
    rcur = ' aria-current="page"' if page == 'rooms' else ''
    fcur = ' aria-current="page"' if page == 'faq' else ''
    ac = lambda i: ' aria-current="page"' if bi == i else ''
    dd_items = ''.join(f'<li><a class="dd-item" href="{L["cn"](i)}"{ac(i)}><span class="n">{b["n"]}</span><span><b>{dot(b)}{esc(b["name"])}</b><small>{esc(b["dist"])}</small></span><svg class="go"><use href="#arrow"/></svg></a></li>' for i, b in enumerate(B))
    return f'''<header class="site" id="top">
  <div class="wrap nav">
    <nav class="nav-links" aria-label="Điều hướng chính">
      <a href="{L["story"]}"{cur}>Câu chuyện</a>
      <a href="{L["rooms"]}"{rcur}>Phòng</a>
      <div class="has-dd" id="dd">
        <button class="dd-toggle{' is-current' if bi is not None else ''}" id="ddToggle" type="button" aria-expanded="false" aria-controls="ddPanel">Chi nhánh <svg><use href="#chev"/></svg></button>
        <div class="dd" id="ddPanel">
          <ul class="dd-list">{dd_items}</ul>
          <div class="dd-preview" id="ddPrev" style="--brc:{B[0]["c"]}"><div class="ph" data-v="{B[0]["v"]}" id="ddPh"></div><span class="dd-cap" id="ddCap">5 chi nhánh</span></div>
        </div>
      </div>
      <a href="{L["faq"]}"{fcur}>Hỏi đáp</a>
    </nav>
    <a class="brand" href="{L["brand"]}" aria-label="Q Home, trang chủ"><svg class="brand-logo"><use href="#qstack"/></svg></a>
    <div class="nav-end">
      <a class="btn btn-solid" href="{L["contact"]}">Liên hệ</a>
      <button class="burger" id="burger" aria-label="Mở menu" aria-expanded="false" aria-controls="mobile-menu"><span></span><span></span></button>
    </div>
  </div>
</header>
'''

def mobile_menu(page, bi=None):
    L = links(page)
    cur = ' aria-current="page"' if page == 'story' else ''
    rcur = ' aria-current="page"' if page == 'rooms' else ''
    fcur = ' aria-current="page"' if page == 'faq' else ''
    current = ' aria-current="page"'
    items = ''.join(f'<a href="{L["cn"](i)}"{current if bi == i else ""}><span>{b["n"]}</span>{b["name"]}<small>{b["dist"]}</small></a>' for i, b in enumerate(B))
    return f'''<div class="mobile-menu" id="mobile-menu" aria-hidden="true">
  <nav aria-label="Menu di động">
    <a href="{L["story"]}"{cur}>Câu chuyện</a>
    <a href="{L["rooms"]}"{rcur}>Phòng</a>
    <a href="{L["faq"]}"{fcur}>Hỏi đáp</a>
    <button class="mm-acc" id="mmAcc" type="button" aria-expanded="false" aria-controls="mmSub">Chi nhánh <svg><use href="#chev"/></svg></button>
    <div class="mm-sub" id="mmSub" hidden>{items}</div>
    <a href="{L["contact"]}"><em>Liên hệ</em></a>
  </nav>
  <div class="mm-foot"><span>5 chi nhánh · Mở cửa 24/7</span><span>Hotline riêng từng chi nhánh ở mục Liên hệ</span></div>
</div>
'''

def footer(page):
    L = links(page)
    br = ''.join(f'<a href="{L["cn"](i)}">{dot(b)}{esc(b["name"])}<span class="foot-addr">{esc(b["addr"])}</span></a>' for i, b in enumerate(B))
    extra = '<button class="replay" id="replayCurtain" type="button">Xem lại màn kéo rèm</button>' if page == 'home' else f'<a class="replay" href="{HOME_URL}">Về trang chủ</a>'
    return f'''<footer class="on-dark">
  <div class="wrap">
    <a class="foot-logo" href="{L["brand"]}" aria-label="Q Home, Một Trải Nghiệm"><svg><use href="#qlogo"/></svg></a>
    <div class="foot">
      <div>
        <h4>Q Home</h4>
        <p style="max-width:30ch">Staycation ấm cúng với 5 chi nhánh <span class="foot-hours">Mở cửa 24/7</span></p>
        <p style="margin-top:14px"><a href="{L["story"]}">Câu chuyện Q Home</a></p>
        <p><a href="{L["rooms"]}">Các phòng</a></p>
        <p><a href="{L["faq"]}">Hỏi đáp &amp; Nội quy lưu trú</a></p>
      </div>
      <div>
        <h4>Chi nhánh</h4>
        {br}
        <p style="margin-top:12px;word-break:break-all">qhome.mottrainghiem@gmail.com</p>
      </div>
      <div>
        <h4>Theo dõi</h4>
        <a href="{CT.FACEBOOK_URL}" target="_blank" rel="noopener">Facebook</a>
        <a href="https://www.instagram.com/qhome.staycation/" target="_blank" rel="noopener">Instagram</a>
        <a href="https://www.tiktok.com/@qhome.staycation" target="_blank" rel="noopener">TikTok</a>
      </div>
    </div>
    <div class="foot-bottom"><span>© <span id="yr">2026</span> Q Home – <span class="tagline">Một Trải Nghiệm</span></span><span class="foot-acts">{extra}<button class="to-top" type="button" data-top aria-label="Lên đầu trang">Lên đầu trang <span class="to-top-ic"><svg><use href="#arrow"/></svg></span></button></span></div>
  </div>
</footer>
'''

def lightbox():
    booking = f'''<div id="lbBooking" class="lb-booking on-dark" hidden>
      <a class="btn btn-solid" id="lbZalo" target="_blank" rel="noopener">Đặt qua Zalo</a>
      <a class="btn btn-line" id="lbFacebook" href="{CT.FACEBOOK_URL}" target="_blank" rel="noopener">Đặt qua Facebook</a>
    </div>'''
    return P['lightbox'].replace('<div class="lb-nav">', booking + '\n    <div class="lb-nav">', 1)


SCRIPTS = '''<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/ScrollTrigger.min.js"></script>
<script src="assets/main.js"></script>
'''

# ---------------- home ----------------
def money(k): return f'{k*1000:,}'.replace(',', '.')

def tier_cards():
    pv = {'Standard': ('p-std', 'Phòng Standard 301, Thích Quảng Đức'), 'Deluxe': ('p-dlx', 'Phòng Deluxe 201, Bàu Cát'),
          'Premium': ('p-prm', 'Phòng Premium 304, Bàu Cát'), 'Suite': ('p-ste', 'Phòng Suite 402, Sư Vạn Hạnh')}
    desc = {'Standard': 'Phòng gọn gàng, mức giá dễ chịu nhất. Phòng 20m² ở Thích Quảng Đức có máy chiếu 100 inch.',
            'Deluxe': 'Hạng phòng có ở cả 5 chi nhánh, mỗi phòng một bảng màu riêng. Lựa chọn quen thuộc cho một tối thư giãn.',
            'Premium': 'Rộng hơn, nhiều góc ngồi và chi tiết trang trí hơn. Nhiều phòng có sofa riêng.',
            'Suite': 'Hạng cao nhất, cả 4 phòng đều có bồn tắm thư giãn. Có ở Sư Vạn Hạnh và Ba Tháng Hai.'}
    out = []
    for k, t in enumerate(TIERS):
        rs = [(b, r) for b in B for r in b['rooms'] if r['tier'] == t]
        brs = [b for b in B if any(row[0] == t for row in b['rows'])]
        m2 = sorted({r['m2'] for _, r in rs if r['m2']})
        size = (f'{m2[0]}m²' if len(m2) == 1 else f'{m2[0]}–{m2[-1]}m²') if m2 else ''
        low = min(row[1][0] for b in B for row in b['rows'] if row[0] == t)
        chips = ''.join(
            f'<a class="tier-chip" style="--brc:{b["c"]}" href="{b["slug"]}.html" title="{esc(b["name"])} sắp mở cửa">{dot(b)}<span>{esc(b["name"])}</span><svg class="tc-arr"><use href="#arrow"/></svg></a>' if b['soon'] else
            f'<a class="tier-chip" style="--brc:{b["c"]}" href="phong.html#{b["slug"]}:{t.lower()}" aria-label="Xem phòng {t} tại {esc(b["name"])}">{dot(b)}<span>{esc(b["name"])}</span><svg class="tc-arr"><use href="#arrow"/></svg></a>'
            for b in brs)
        v, cap = pv[t]
        meta = f'<span>{len(rs)}{"+" if any(x["name"] == "Lê Đại Hành" for x in brs) else ""} phòng</span>' + (f'<span>{size}</span>' if size else '')
        out.append(f'''
          <article class="room">
            <div class="room-media"><div class="ph" data-v="{v}" role="img" aria-label="{cap}"></div><div class="room-info"><span class="room-no">HẠNG 0{k+1}</span><h3>{t}</h3><p>{desc[t]}</p><div class="room-meta">{meta}</div></div></div>
            <div class="tags-wrap"><p class="tags-t">Có tại</p><div class="tags" aria-label="Có tại các chi nhánh">{chips}</div></div>
            <div class="room-foot"><span>Từ <b>{money(low)}đ</b> · combo 2H</span><a href="#chi-nhanh">Bảng giá {ARROW.replace('<svg>', '<svg width="14" height="14">')}</a></div>
          </article>''')
    return ''.join(out)

def home_main():
    m = P['main']
    # thẻ hạng phòng
    a = m.index('<div class="rooms-track">') + len('<div class="rooms-track">'); b = m.index('<div class="room-end">')
    m = m[:a] + tier_cards() + '\n          ' + m[b:]
    m = m.replace('<div class="wrap"><div class="rooms-progress"><i></i></div></div>', '<div class="wrap rooms-ctrl"><div class="rooms-progress"><i></i></div><div class="rooms-arrows"><button class="rooms-arrow" id="roomsPrev" type="button" aria-label="Hạng phòng trước"><svg><use href="#arrow"/></svg></button><button class="rooms-arrow" id="roomsNext" type="button" aria-label="Hạng phòng sau"><svg><use href="#arrow"/></svg></button></div></div>', 1)
    # gallery: ảnh thật
    G = [
        ('g1', 'p-k1', 'Bảng hiệu Welcome Home', ''),
        ('g2', 'p-k2', 'Bồn tắm giữa vườn, Suite 401 Ba Tháng Hai', 'ba-thang-hai'),
        ('g3', 'p-k3', 'Đèn đọc sách, Thích Quảng Đức', 'thich-quang-duc'),
        ('g4', 'p-k4', 'Phòng tắm gạch xanh, Bàu Cát', 'bau-cat'),
        ('g5', 'p-k5', 'Bàn làm việc, Bàu Cát', 'bau-cat'),
        ('g6', 'p-k6', 'Ghế vàng cạnh cửa sổ, Thích Quảng Đức', 'thich-quang-duc'),
        ('g7', 'p-k7', 'Phòng Premium 102, Ba Tháng Hai', 'ba-thang-hai'),
    ]
    branch_slugs = {b['slug'] for b in B}
    slug_by_phone = {b['phone']: b['slug'] for b in B if b['phone']}
    original_phone = {CT.slugify(b['name']): b['phone'] for b in CT.default_branches()}
    for g, v, cap, slug in G:
        if slug and slug not in branch_slugs:
            slug = slug_by_phone.get(original_phone[slug], '')
        m = re.sub(r'<button class="g-item ' + g + r'"[^>]*>.*?<span class="zoom">',
                   f'<button class="g-item {g}" data-reveal data-v="{v}" data-cap="{cap}" data-branch-slug="{slug}" aria-label="Xem ảnh: {cap}"><div class="ph" data-v="{v}"></div><span class="zoom">', m, count=1, flags=re.S)
    m = m.replace('Bấm vào ảnh để xem lớn. Trên điện thoại, vuốt sang để xem ảnh tiếp theo.', 'Bấm vào ảnh để xem lớn, vuốt sang để xem ảnh tiếp theo')
    # khối phụ thuộc dữ liệu chi nhánh
    m = re.sub(r'<div class="br-list" role="tablist" aria-label="Chọn chi nhánh" data-reveal>.*?</div>\s*<article', lambda mo: '<div class="br-list" role="tablist" aria-label="Chọn chi nhánh" data-reveal>' + CT.br_tabs(B) + '</div>\n        <article', m, count=1, flags=re.S)
    m = re.sub(r'(<ul class="hotlines" data-reveal aria-label="Hotline từng chi nhánh">).*?(</ul>)', lambda mo: mo.group(1) + CT.hotlines(B) + mo.group(2), m, count=1, flags=re.S)
    m = re.sub(r'(<section class="section loc" id="chi-nhanh" style=")[^"]*(")', lambda mo: mo.group(1) + f'--brc:{B[0]["c"]};--bron:{B[0]["ink"]};--brt:{B[0]["t"]}' + mo.group(2), m, count=1)
    # danh sách phòng trong thẻ chi nhánh
    b0 = B[0]
    for element_id, value in (
        ('brNo', f'Chi nhánh {b0["n"]} · {b0["dist"]}'), ('brName', b0['name']),
        ('brAddr', b0['addr']), ('brCapName', b0['name']),
    ):
        m = re.sub(r'(id="' + element_id + r'">)[^<]*', lambda mo: mo[1] + esc(value), m, count=1)
    m = re.sub(r'(id="brZalo" href=")[^"]*', lambda mo: mo[1] + 'https://zalo.me/' + b0['phone'], m, count=1)
    m = re.sub(r'(id="brMap" href=")[^"]*', lambda mo: mo[1] + esc(b0['map']), m, count=1)
    rooms_html = f'''
          <div class="br-rooms br-feat">
            <ul class="pfeat" id="brFeat" aria-label="Tiện ích"></ul>
          </div>'''
    m = m.replace('<a class="btn btn-line" id="brCall" href="tel:', f'<a class="btn btn-line" id="brPage" href="{B[0]["slug"]}.html">Xem phòng &amp; giá</a>\n                <a class="btn btn-line" id="brCall" href="tel:', 1)
    anchor = '<ul class="pnotes" id="brNotes">'
    i = m.index(anchor); j = m.index('</div>', m.index('</ul>', i)) + len('</div>')
    m = m[:j] + rooms_html + m[j:]
    # nút dẫn sang trang Phòng từ mục Hạng phòng
    m = re.sub(r'(<section class="rooms on-dark" id="phong">.*?<div class="wrap rooms-head">.*?)<p data-reveal>(.*?)</p>', lambda mo: mo.group(1) + f'<div class="rooms-head-side" data-reveal><p>{mo.group(2)}</p><a class="btn btn-line rooms-all" href="phong.html">Xem phòng từng chi nhánh {ARROW}</a></div>', m, count=1, flags=re.S)
    # nút dẫn sang trang Câu chuyện
    i = m.index('<div class="facts" data-reveal>'); j = i
    for _ in range(4): j = m.index('</div>', j) + len('</div>')
    m = m[:j] + f'\n        <a class="btn btn-line home-story-link" href="cau-chuyen.html" data-reveal>Đọc câu chuyện Q Home {ARROW}</a>' + m[j:]
    return m

def trim_dots(html):
    """Bỏ dấu chấm cuối ở tiêu đề và ở các dòng chỉ có một câu (giữ dấu chấm của đoạn nhiều câu)."""
    def one(mo):
        tag, attrs, inner = mo.group(1), mo.group(2), mo.group(3)
        plain = re.sub(r'<[^>]+>', '', inner).strip()
        if not plain.endswith('.') or plain.endswith('...'): return mo.group(0)
        if tag == 'p' and 'display' not in attrs and re.search(r'[.?!]\s', plain): return mo.group(0)
        return f'<{tag}{attrs}>' + re.sub(r'\.((?:\s|</(?:em|b|span|i)>)*)$', r'\1', inner) + f'</{tag}>'
    return re.sub(r'<(h1|h2|h3|h4|p|li|small|span)((?:\s[^>]*)?)>((?:(?!<(?:h1|h2|h3|h4|p|li|div|ul|svg)\b).)*?)</\1>', one, html, flags=re.S)

def page_home():
    body = (f'<body data-page="home">\n{P["defs"]}\n\n{P["curtain"]}\n\n{P["badge"]}\n\n{header("home")}\n{mobile_menu("home")}\n'
            f'{home_main()}\n\n{footer("home")}\n{lightbox()}\n\n{CT.widget(B)}\n\n{P["toast"]}\n\n{SCRIPTS}</body>\n</html>\n')
    return head('Q Home Staycation · Staycation Sài Gòn, 5 chi nhánh mở cửa 24/7', 'Q Home Staycation: 5 chi nhánh staycation tại TP.HCM (' + ', '.join(dict.fromkeys(b['dist'] for b in B)) + '). Phòng theo giờ, qua đêm và theo ngày, mỗi phòng một bảng màu riêng. Mở cửa 24/7.', 'home', -1) + body

# ---------------- story ----------------
HOMES = {
    'Bàu Cát': ('Sáng, sạch và đầy màu', 'Phòng trắng sáng, đầu giường nhung và gạch ốp mỗi phòng một màu: đỏ, hồng, xanh rêu, xanh navy. 10 phòng Deluxe và Premium.'),
    'Sư Vạn Hạnh': ('Rộng rãi, tối giản, có bồn tắm', 'Phòng rộng 20–32m², tường trắng, sàn gỗ và tranh nghệ thuật. Ba phòng Suite có bồn tắm nằm và ban công.'),
    'Ba Tháng Hai': ('Một khu vườn trong phòng', 'Gương lượn sóng, tường sọc và ban công ở hầu hết các phòng. Suite 401 có bồn tắm đá giữa vườn cây. Chi nhánh duy nhất có đủ bốn hạng phòng.'),
    'Lê Đại Hành': ('Ấm như phòng khách nhà mình', 'Sofa xanh rêu, rèm vải mỏng và đèn ngủ vàng. Gần gũi, giản dị, ở Phường Phú Thọ.'),
    'Thích Quảng Đức': ('Mỗi phòng một sắc màu', 'Tường hồng, cam, xanh rêu và máy chiếu 100 inch. Có bếp chung, bãi đậu xe hơi và khu vườn có ghế ngồi, trong hẻm yên tĩnh ở Phường Đức Nhuận.'),
}
def hcards():
    out = []
    for i, b in enumerate(B):
        tag, desc = b['tagline'], b['desc']
        tiers = ''.join(f'<span>{r[0]}</span>' for r in b['rows'])
        label = ''
        out.append(f'''      <article class="hcard" style="--i:{i};--hc:{b["c"]};--hink:{b["ink"]}">
        <div class="hcard-text">
          <div>
            <span class="n">CHI NHÁNH {b["n"]} · {b["dist"].upper()}{(' · ' + str(len(b['rooms'])) + ' PHÒNG') if not b['soon'] else ''}</span>
            <h3>{b["name"]}</h3>
            <p class="tag">{tag}</p>
          </div>
          <div>
            <p>{desc}</p>
            <div class="tiers" aria-label="Hạng phòng">{tiers}</div>
          </div>
          <a class="go" href="{b['slug']}.html">{'Sắp ra mắt' if b['soon'] else 'Xem phòng &amp; bảng giá'} {ARROW}</a>
        </div>
        <div class="hcard-media"><div class="ph" data-v="{b["v"]}" style="--brc:{b["c"]}">{label}</div></div>
      </article>''')
    return '\n'.join(out)

def story_main():
    return f'''<main>
  <!-- HERO -->
  <section class="s-hero">
    <div class="wrap s-hero-grid">
      <div class="s-hero-copy">
        <p class="eyebrow" data-load>Câu chuyện · Q Home</p>
        <h1 class="display">
          <span class="line"><span>Một chiếc Home</span></span>
          <span class="line"><span>mà tụi mình</span></span>
          <span class="line"><span>gọi là <span class="ital">Nhà</span></span></span>
        </h1>
        <div class="s-intro" data-load>
          <p class="lede">Q Home bắt đầu từ một ý nghĩ rất đơn giản: tạo nên một nơi để bạn có thể thật sự “trở về”.</p>
          <p class="lede">Vì thế, mỗi chi tiết tại Q Home đều được lựa chọn và chăm chút bằng sự kỹ lưỡng như cách bạn chọn vật dụng cho chính ngôi nhà của mình.</p>
          <p class="lede">Từ giường bọc vải êm ái, hạn chế va chạm khi nghỉ ngơi, đến ga nệm chất liệu Tencel mềm mát, hạn chế bụi vải. Từng chất liệu đều được cân nhắc để mang lại cảm giác thoải mái trong suốt thời gian lưu trú.</p>
          <p class="lede">Cùng với quy trình dọn dẹp tỉ mỉ từng góc nhỏ, Q Home mong muốn mỗi lần bạn bước vào phòng đều là một lần cảm nhận được sự sạch sẽ, dễ chịu và thân thuộc.</p>
        </div>
        <div class="s-meta" data-load>
          <div><b>5</b><span>ngôi nhà</span></div>
          <div><b>40+</b><span>phòng nghỉ</span></div>
          <div><b>24/7</b><span>luôn mở cửa</span></div>
        </div>
      </div>
      <div class="arch s-hero-arch"><div class="ph" data-v="p-storyq" style="--pos:58% 60%" role="img" aria-label="Không gian sảnh Q Home với trần đỏ và sofa xanh"></div></div>
    </div>
  </section>

  <!-- LOGO -->
  <section class="s-logo on-dark" aria-labelledby="logoT">
    <div class="s-logo-pin">
      <div class="wrap s-logo-grid">
        <div class="s-mark">
          <svg role="img" aria-label="Logo Q Home: chữ Q là một ô cửa vòm, góc dưới là mái nhà có ô cửa sổ, bên dưới là chữ HOME"><use href="#qstack"/></svg>
        </div>
        <div class="s-logo-text">
          <p class="eyebrow">Ý nghĩa logo</p>
          <h2 class="display" id="logoT">Chữ Q là <em>một ô cửa.</em></h2>
          <ol class="s-notes">
            <li class="s-note"><span class="n">1</span><div><h3>Ô cửa vòm</h3><p>Chữ Q được vẽ thành một ô cửa vòm. Bước qua cánh cửa ấy là bước vào nhà, để lại phía sau tiếng còi xe và lịch hẹn.</p></div></li>
            <li class="s-note"><span class="n">2</span><div><h3>Mái nhà nhỏ</h3><p>Góc dưới của chữ Q gập lại thành một mái nhà có ô cửa sổ nhỏ. Một lời nhắc rằng ở đây bạn đang về, chứ không phải đi xa.</p></div></li>
            <li class="s-note"><span class="n">3</span><div><h3>HOME</h3><p>Bên dưới là chữ HOME. Mỗi chi nhánh là một ngôi nhà, và tụi mình gọi tất cả là Home.</p></div></li>
          </ol>
        </div>
      </div>
    </div>
  </section>

  <!-- VIDEO -->
  <section class="section s-video" aria-labelledby="videoT">
    <div class="wrap s-video-grid">
      <div class="s-video-copy">
        <p class="eyebrow" data-reveal>Hậu trường</p>
        <h2 class="display" id="videoT">Mọi trải nghiệm tốt <em>bắt&nbsp;đầu từ một chi tiết nhỏ.</em></h2>
        <p class="lede" data-reveal>Từ những buổi đi tìm chiếc giường chuẩn 5 sao, bảng ý tưởng dán kín tường, đến lúc tự tay khiêng từng tấm nệm vào phòng. Vì với Q Home, chiếc giường là nơi nâng niu cảm xúc của bạn sau một ngày dài.</p>
      </div>
      <div class="s-video-frame" data-reveal>
        <video class="s-vid" id="sVid" src="assets/video/qhome-hau-truong.mp4" poster="assets/video/qhome-hau-truong.webp" playsinline muted loop preload="none" aria-label="Video hậu trường Q Home: đi tìm chiếc giường chuẩn 5 sao"></video>
        <button class="s-vid-play" id="sVidPlay" type="button" aria-label="Phát video"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg></button>
        <button class="s-vid-sound" id="sVidSound" type="button" aria-pressed="false" aria-label="Bật tiếng"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z" fill="currentColor"/><path class="on" d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><path class="off" d="M16 9.5l5 5M21 9.5l-5 5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button>
      </div>
    </div>
  </section>

  <!-- MANIFESTO -->
  <section class="s-manifesto">
    <div class="wrap">
      <p class="eyebrow" data-reveal>Điều tụi mình tin</p>
      <p class="s-manifesto-text">Nghỉ ngơi không cần đi xa. Chỉ cần một căn phòng ấm, một ánh đèn vàng, một bồn nước nóng và đủ yên để nghe thấy chính mình. Ở Q Home, bạn được phép <em>dừng lại tất cả, và bắt đầu chữa lành.</em></p>
      <div class="s-pillars">
        <div class="s-pillar" data-reveal><h3>Dừng lại</h3><p>Tắt bớt thông báo, đặt điện thoại xuống. Ở đây không có gì phải vội.</p></div>
        <div class="s-pillar" data-reveal><h3>Thả lỏng</h3><p>Bồn nước ấm, ánh đèn vàng, chăn gối mềm. Mọi thứ được sắp đặt để bạn nghỉ cho thật.</p></div>
        <div class="s-pillar" data-reveal><h3>Trở về</h3><p>Rời Q Home với một cái đầu nhẹ hơn, và một lý do để quay lại.</p></div>
      </div>
    </div>
  </section>

  <!-- FIVE HOMES -->
  <section class="s-homes" aria-labelledby="homesT">
    <div class="wrap">
      <div class="s-homes-head">
        <div>
          <p class="eyebrow" data-reveal>Năm ngôi nhà</p>
          <h2 class="display" id="homesT">Mỗi nhà <em>một tính cách.</em></h2>
        </div>
        <p class="lede" data-reveal>Cùng một cảm giác về nhà, nhưng mỗi chi nhánh có màu sắc và câu chuyện riêng.</p>
      </div>
      <div class="stack">
{hcards()}
      </div>
    </div>
  </section>

  <!-- A DAY -->
  <section class="section s-day" aria-labelledby="dayT">
    <div class="wrap">
      <p class="eyebrow" data-reveal>Một ngày ở Q Home</p>
      <h2 class="display" id="dayT">Ghé lúc nào <em>cũng được.</em></h2>
      <div class="day-track">
        <div class="day-line" aria-hidden="true"><i></i></div>
        <div class="day-stop"><time>11:00–22:00</time><b>Combo 2 giờ, 3 giờ</b><p>Khung giờ linh hoạt mỗi ngày, thêm giờ khi cần</p></div>
        <div class="day-stop"><time datetime="14:00">14:00</time><b>Nhận phòng ngày</b><p>Ở trọn từ đầu giờ chiều đến 11:00 hôm sau.</p></div>
        <div class="day-stop"><time datetime="22:00">22:00</time><b>Nhận phòng qua đêm</b><p>Tắm nước ấm, ngủ một giấc thật sâu.</p></div>
        <div class="day-stop"><time datetime="11:00">11:00</time><b>Trả phòng</b><p>Không cần báo thức sớm. Về nhà với một cái đầu nhẹ hơn.</p></div>
      </div>
    </div>
  </section>

  <!-- CTA -->
  <section class="section s-cta on-dark">
    <div class="contact-glow"></div>
    <div class="wrap s-cta-inner">
      <p class="eyebrow" data-reveal>Hẹn gặp ở nhà</p>
      <h2 class="display">Về nhà <em>một chút?</em></h2>
      <p data-reveal>Chọn một trong năm ngôi nhà, nhắn hoặc gọi chi nhánh đó. Tụi mình giữ phòng cho bạn.</p>
      <div class="s-cta-actions" data-reveal>
        <a class="btn btn-solid" href="{HOME_URL}#chi-nhanh">Chọn chi nhánh {ARROW}</a>
        <button class="btn btn-line" type="button" data-open-cw="call">Gọi đặt phòng</button>
      </div>
    </div>
  </section>
</main>'''

def page_story():
    body = (f'<body data-page="story">\n{P["defs"]}\n\n{P["badge"]}\n\n{header("story")}\n{mobile_menu("story")}\n'
            f'{story_main()}\n\n{footer("story")}\n{CT.widget(B)}\n\n{P["toast"]}\n\n{SCRIPTS}</body>\n</html>\n')
    return head('Câu chuyện Q Home', 'Câu chuyện Q Home – Một Trải Nghiệm: ý nghĩa logo, điều tụi mình tin và năm ngôi nhà.', 'story', -1) + body

# ---------------- branch pages ----------------
def others(bi):
    out = []
    for i, b in enumerate(B):
        if i == bi: continue
        soon = '<span class="soon">Sắp ra mắt</span>' if b['soon'] else ''
        out.append(f'<a class="other" href="{b["slug"]}.html" style="--hc:{b["c"]};--hink:{b["ink"]}">{soon}<div><span class="n">CHI NHÁNH {b["n"]}</span><h3>{b["name"]}</h3><small>{b["dist"]}</small></div><span class="go">Xem chi nhánh {ARROW}</span></a>')
    return f"""  <section class="section bp-others" aria-labelledby="othT">
    <div class="wrap">
      <div class="bp-head"><div><p class="eyebrow" data-reveal>Ghé nhà khác</p><h2 class="display" id="othT">Bốn ngôi nhà <em>còn lại.</em></h2></div></div>
      <div class="others" data-reveal>{''.join(out)}</div>
    </div>
  </section>"""

def bvars(b): return f'--brc:{b["c"]};--bron:{b["ink"]};--brt:{b["t"]}'

def contact_bits(b):
    return f"""<div class="bp-addr" data-load>
          <b>{b['addr']}</b>
          <span>Hotline <span class="phone-num">{b['phoneTxt']}</span> · Mở cửa 24/7</span>
        </div>
        <div class="bp-actions" data-load>
          <a class="btn btn-solid" href="https://zalo.me/{b['phone']}" target="_blank" rel="noopener">Đặt phòng qua Zalo {ARROW}</a>
          <a class="btn btn-line" href="tel:{b['phone']}">Gọi {b['phoneTxt']}</a>
          <a class="btn btn-line" href="{b['map']}" target="_blank" rel="noopener">Chỉ đường</a>
        </div>"""

def branch_main(bi):
    b = B[bi]; tag, desc = b['tagline'], b['desc']
    tiers = [r[0] for r in b['rows']]
    m2 = sorted({r['m2'] for r in b['rooms'] if r['m2']})
    size = (f'{m2[0]}–{m2[-1]}m²' if len(m2) > 1 else f'{m2[0]}m²') if m2 else ''
    low = min(r[1][0] for r in b['rows'])
    rows = ''.join(f'<tr><th scope="row">{t}</th>' + ''.join(f'<td>{money(x)}</td>' for x in v) + '</tr>' for t, v in b['rows'])
    notes = ''.join(f'<li>{x}</li>' for x in b['notes'])
    near = ''.join(f'<li><span>{k}</span><span>{v}</span></li>' for k, v in [('Địa chỉ', b['addr']), ('Hotline', b['phoneTxt']), ('Giờ mở cửa', 'Mở cửa 24/7, nhận khách theo giờ, qua đêm và theo ngày'), ('Tiện ích', ', '.join(b['feat']))])
    return f"""<main class="bp" style="{bvars(b)}">
  <section class="bp-hero">
    <div class="wrap bp-hero-grid">
      <div class="bp-hero-copy">
        <nav class="crumbs" aria-label="Vị trí trang" data-load><a href="{HOME_URL}">Trang chủ</a><span aria-hidden="true">/</span><a href="{HOME_URL}#chi-nhanh">Chi nhánh</a><span aria-hidden="true">/</span><span aria-current="page">{b['name']}</span></nav>
        <p class="eyebrow" data-load>Chi nhánh {b['n']} · {b['dist']}</p>
        <h1 class="display"><span class="line"><span>{b['name']}</span></span></h1>
        <p class="bp-tag" data-load>{tag}</p>
        <p class="lede" data-load>{desc}</p>
        {contact_bits(b)}
      </div>
      <div class="bp-visual"><div class="arch bp-hero-arch"><div class="ph" data-v="{b['v']}" role="img" aria-label="Phòng tại chi nhánh {b['name']}"></div></div></div>
    </div>
    <div class="bp-stats"><div class="wrap">
      <div class="bp-stat"><b>{len(b['rooms'])}</b><span>phòng nghỉ</span></div>
      <div class="bp-stat"><b>{len(tiers)} hạng</b><span>{', '.join(tiers)}</span></div>
      {f'<div class="bp-stat"><b>{size}</b><span>diện tích phòng</span></div>' if size else '<div class="bp-stat"><b>24/7</b><span>mở cửa mọi ngày</span></div>'}
      <div class="bp-stat"><b>Từ {money(low)}đ</b><span>combo 2 giờ</span></div>
    </div></div>
  </section>

  <section class="section" id="cac-phong" aria-labelledby="roomsT">
    <div class="wrap">
      <div class="bp-head">
        <div><p class="eyebrow" data-reveal>Các phòng</p><h2 class="display" id="roomsT">{len(b['rooms'])} phòng, <em>mỗi phòng một vẻ.</em></h2></div>
        <p class="lede" data-reveal>Bấm vào phòng để xem ảnh chi tiết, dùng mũi tên để xem phòng kế tiếp.</p>
      </div>
      <div class="br-rooms" data-reveal>
        <div class="br-rooms-head"><h4>Các phòng<small id="brRoomCount"></small></h4></div>
        <ul class="pfeat" id="brFeat" aria-label="Tiện ích"></ul>
        <div id="brRooms"></div>
      </div>
    </div>
  </section>

  <section class="section bp-price" id="bang-gia" aria-labelledby="priceT">
    <div class="wrap">
      <div class="bp-head">
        <div><p class="eyebrow" data-reveal>Bảng giá</p><h2 class="display" id="priceT">Giá phòng <em>{b['name']}.</em></h2></div>
        <p class="lede" data-reveal>Giá có thể thay đổi vào dịp lễ, nhắn chi nhánh để có giá chính xác</p>
      </div>
      <div data-reveal>
        <div class="price-scroll">
          <table class="ptable">
            <caption>Bảng giá phòng chi nhánh {b['name']} · đơn vị: đồng</caption>
            <thead><tr><th scope="col">Hạng phòng</th><th scope="col">Combo 2H<small>11h–22h</small></th><th scope="col">Combo 3H<small>11h–22h</small></th><th scope="col">Giờ tiếp theo</th><th scope="col">Qua đêm<small>22h–11h</small></th><th scope="col">Phòng ngày<small>14h–11h</small></th></tr></thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
        <ul class="pnotes">{notes}</ul>
        <div class="bp-times">
          <div class="bp-time"><b>11:00–22:00</b><span>Khung giờ linh hoạt cho combo 2 giờ, 3 giờ, áp dụng mỗi ngày</span></div>
          <div class="bp-time"><b>22:00</b><span>Nhận phòng qua đêm, trả 11:00</span></div>
          <div class="bp-time"><b>14:00</b><span>Nhận phòng ngày, trả 11:00 hôm sau</span></div>
        </div>
      </div>
    </div>
  </section>

  <section class="section" id="vi-tri" aria-labelledby="locT">
    <div class="wrap bp-loc-grid">
      <div class="bp-loc-card" data-reveal>
        <p class="eyebrow">Đường đến nhà</p>
        <h3 id="locT">{b['addr']}</h3>
        <p>Mở Google Maps để chỉ đường. Đến nơi gọi hotline, tụi mình ra đón.</p>
        <a class="btn" href="{b['map']}" target="_blank" rel="noopener">Mở Google Maps {ARROW}</a>
      </div>
      <ul class="bp-loc-list" data-reveal>{near}</ul>
    </div>
  </section>

{others(bi)}
</main>"""

def soon_main(bi):
    b = B[bi]
    ring = (b['name'] + ' · COMING SOON · ' + b['dist'] + ' ·').upper()
    return f"""<main class="bp bp-soon" style="{bvars(b)}">
  <section class="soon-hero">
    <div class="wrap">
      <nav class="crumbs" aria-label="Vị trí trang" data-load style="margin-bottom:28px"><a href="{HOME_URL}">Trang chủ</a><span aria-hidden="true">/</span><a href="{HOME_URL}#chi-nhanh">Chi nhánh</a><span aria-hidden="true">/</span><span aria-current="page">{b['name']}</span></nav>
      <div class="soon-grid">
        <div class="soon-visual">
          <div class="arch"><div class="ph" data-v="{b['v']}" role="img" aria-label="Phòng chi nhánh {b['name']}"></div></div>
          <div class="soon-stamp" aria-hidden="true">
            <svg viewBox="0 0 128 128"><defs><path id="soonC" d="M64 64m-46 0a46 46 0 1 1 92 0a46 46 0 1 1-92 0"/></defs><text font-family="Be Vietnam Pro, sans-serif" font-size="9.6" letter-spacing="2.6" fill="currentColor"><textPath href="#soonC">{ring}</textPath></text></svg>
            <i>Q</i>
          </div>
        </div>
        <div class="soon-copy">
          <p class="eyebrow" data-load>Chi nhánh {b['n']} · {b['dist']}</p>
          <h1 class="display"><span class="line"><span>{b['name']}</span></span></h1>
          <p class="soon-big" data-load><span>Coming soon</span><span class="soon-dots" aria-hidden="true"><span>.</span><span>.</span><span>.</span></span></p>
          <p class="lede" data-load>Trang của {b['name']} đang được hoàn thiện với ảnh phòng, danh sách phòng và bảng giá chi tiết. Trong lúc chờ, chi nhánh vẫn mở cửa 24/7, bạn cứ gọi hoặc nhắn để đặt phòng.</p>
          <ul class="soon-list" data-load aria-label="Sắp cập nhật"><li class="lbl">Sắp cập nhật</li><li>Ảnh từng phòng</li><li>Danh sách phòng</li><li>Bảng giá chi tiết</li></ul>
          {contact_bits(b)}
        </div>
      </div>
    </div>
  </section>

{others(bi)}
</main>"""

def page_branch(bi):
    b = B[bi]
    mainc = soon_main(bi) if b['soon'] else branch_main(bi)
    body = (f'<body data-page="branch" data-branch="{bi}">\n{P["defs"]}\n\n{P["badge"]}\n\n{header("branch", bi)}\n{mobile_menu("branch", bi)}\n'
            f'{mainc}\n\n{footer("branch")}\n{lightbox()}\n\n{CT.widget(B)}\n\n{P["toast"]}\n\n{SCRIPTS}</body>\n</html>\n')
    title = f'Q Home {b["name"]} · Staycation {b["dist"]}'
    desc = f'Q Home {b["name"]}, {b["addr"]}. Hotline {b["phoneTxt"]}. Mở cửa 24/7.' + (f' {len(b["rooms"])} phòng, bảng giá và ảnh từng phòng.' if not b['soon'] else ' Trang đang được hoàn thiện.')
    cov = (b['cover'] or {}).get('src') or ''
    return head(title, desc, b['slug'], bi, image=abs_url(cov) if re.search(r'\.(jpe?g|png)$', cov, re.I) else None) + body

# ---------------- rooms page ----------------
OPEN_LABEL = 'Mở cửa bước vào'
def rooms_main():
    total = sum(len(b['rooms']) for b in B)
    slides = []
    for i, b in enumerate(B):
        tiers = [t for t in TIERS if any(r['tier'] == t for r in b['rooms'])] or [r[0] for r in b['rows']]
        cnt = f'{len(b["rooms"])} phòng · {", ".join(tiers)}' if not b['soon'] else 'Đang hoàn thiện'
        btn = (f'<a class="rc-open" href="{b["slug"]}.html">Ghé xem trước {ARROW}</a>' if b['soon'] else
               f'<button class="rc-open" type="button" data-open="{i}" aria-haspopup="dialog">{OPEN_LABEL} {ARROW}</button>')
        soon = '<span class="rc-soon">Sắp mở cửa</span>' if b['soon'] else ''
        slides.append(f"""<article class="rc-slide" style="{bvars(b)}" role="group" aria-roledescription="slide" aria-label="{i+1} / {len(B)}: {esc(b['name'])}">
          <div class="rc-media"><div class="ph" data-v="{b['v']}" role="img" aria-label="Phòng tại chi nhánh {esc(b['name'])}"></div></div>
          {soon}
          <div class="rc-info">
            <span class="rc-n">{b['n']}</span>
            <p class="rc-dist">{esc(b['dist'])}</p>
            <h2 class="rc-name">{esc(b['name'])}</h2>
            <p class="rc-tag">{esc(b['tagline'])}</p>
            <p class="rc-count">{cnt}</p>
          </div>
          {btn}
        </article>""")
    dots = ''.join(f'<button class="rc-dot" type="button" style="--brc:{b["c"]}" aria-label="{esc(b["name"])}"><i></i><span>{esc(b["name"])}</span></button>' for b in B)
    return f"""<main class="rp">
  <section class="rp-hero">
    <div class="wrap rp-hero-in">
      <nav class="crumbs" aria-label="Vị trí trang" data-load><a href="{HOME_URL}">Trang chủ</a><span aria-hidden="true">/</span><span aria-current="page">Phòng</span></nav>
      <p class="eyebrow" data-load>Phòng · {len(B)} ngôi nhà</p>
      <div class="rp-hero-row">
      <h1 class="display"><span class="line"><span>Mỗi cánh cửa,</span></span><span class="line"><span><span class="ital">một căn phòng.</span></span></span></h1>
      <p class="lede" data-load>Năm ngôi nhà, hơn {total // 10 * 10} căn phòng, mỗi căn một bảng màu riêng. Lướt qua từng chi nhánh, chọn một cánh cửa rồi bước vào xem.</p>
      </div>
    </div>
  </section>

  <section class="rc" aria-roledescription="carousel" aria-label="{len(B)} chi nhánh Q Home">
    <div class="rc-track" id="rcTrack" tabindex="0" aria-label="Kéo hoặc dùng phím mũi tên để xem chi nhánh khác">
        {''.join(slides)}
    </div>
    <div class="wrap rc-ctrl">
      <p class="rc-now" aria-live="polite"><b id="rcNo">01</b><span>/ {len(B):02d}</span><em id="rcName">{esc(B[0]['name'])}</em></p>
      <div class="rc-dots" role="group" aria-label="Chọn chi nhánh">{dots}</div>
      <div class="rc-arrows"><button class="rc-arrow" id="rcPrev" type="button" aria-label="Chi nhánh trước"><svg><use href="#arrow"/></svg></button><button class="rc-arrow" id="rcNext" type="button" aria-label="Chi nhánh sau"><svg><use href="#arrow"/></svg></button></div>
    </div>
  </section>

  <section class="section rp-outro">
    <div class="wrap rp-outro-in" data-reveal>
      <p class="display">Ưng căn nào, <br><em>nhắn tụi mình nghen</em></p>
      <p class="lede">Giá và phòng trống thay đổi theo giờ, tụi mình sẽ tư vấn chính xác nhất qua Messenger, Zalo hoặc Hotline</p>
      <a class="btn btn-solid" href="{HOME_URL}#lien-he">Liên hệ đặt phòng {ARROW}</a>
    </div>
  </section>
</main>

<div class="rsheet" id="rSheet" role="dialog" aria-modal="true" aria-labelledby="rsName" hidden>
  <div class="rsheet-bg" data-close></div>
  <div class="rsheet-panel" data-lenis-prevent>
    <div class="rs-head">
      <div class="rs-title">
        <p class="eyebrow" id="rsNo"></p>
        <h2 class="display" id="rsName"></h2>
        <p class="rs-tag" id="rsTag"></p>
      </div>
      <button class="rs-close" id="rsClose" type="button" aria-label="Đóng danh sách phòng" data-close><svg><use href="#i-close"/></svg></button>
    </div>
    <ul class="pfeat rs-feat" id="rsFeat" aria-label="Tiện ích"></ul>
    <p class="rs-hint">Bấm vào phòng để xem ảnh, dùng mũi tên để xem phòng kế tiếp.</p>
    <div class="rs-rooms" id="rsRooms"></div>
    <div class="rs-foot"><a class="btn btn-line" id="rsPage" href="#">Xem trang chi nhánh {ARROW}</a><a class="btn btn-solid" id="rsZalo" href="#" target="_blank" rel="noopener">Đặt qua Zalo</a><a class="btn btn-line" id="rsFacebook" href="{CT.FACEBOOK_URL}" target="_blank" rel="noopener">Đặt qua Facebook</a></div>
  </div>
</div>"""

def page_rooms():
    body = (f'<body data-page="rooms">\n{P["defs"]}\n\n{P["badge"]}\n\n{header("rooms")}\n{mobile_menu("rooms")}\n'
            f'{rooms_main()}\n\n{footer("rooms")}\n{lightbox()}\n\n{CT.widget(B)}\n\n{P["toast"]}\n\n{SCRIPTS}</body>\n</html>\n')
    return head('Phòng · Q Home Staycation', 'Xem ảnh phòng tại các chi nhánh Q Home: ' + ', '.join(b['name'] for b in B) + '. Mỗi phòng một bảng màu riêng.', 'rooms', None) + body


# ---------------- FAQ (theo nội quy lưu trú) ----------------
# <b class="key"> = quy định quan trọng, tô màu nổi bật
FAQ = [
  ('nhan-tra-phong', 'Nhận & trả phòng', [
    ('Giờ nhận phòng và trả phòng là khi nào?',
     '<p>Giờ nhận và trả phòng theo đúng khung giờ bạn đã đặt. Ví dụ đặt từ 12:00 đến 15:00 thì nhận phòng lúc 12:00 và trả phòng lúc 15:00</p>'),
    ('Combo 2 giờ, 3 giờ áp dụng vào khung giờ nào?',
     '<p>Giá combo theo giờ áp dụng trong khung giờ linh hoạt <b class="key">từ 11:00 đến 22:00</b> mỗi ngày. Sau 22:00, bạn chọn combo qua đêm 22:00–11:00</p>'),
    ('Mình muốn nhận phòng sớm hoặc trả phòng muộn hơn được không?',
     '<p>Được, nếu phòng còn trống. Bạn nhắn chi nhánh trước để tụi mình sắp xếp, phần thời gian thêm tính theo giá niêm yết</p>'),
    ('Trả phòng trễ có tính phụ thu không?',
     '<p>Có. <b class="key">Trả phòng trễ từ 15 phút sẽ tính phụ thu</b>. Bạn cần thêm giờ thì nhắn chi nhánh sớm, tụi mình kiểm tra phòng trống và báo mức phí trước</p>'),
    ('Trả phòng sớm hơn giờ đã đặt thì có được giảm giá hay hoàn tiền không?',
     '<p>Khi bạn trả phòng sớm hơn khung giờ đã đặt, Q Home <b class="key">không điều chỉnh giá và không hoàn tiền</b> phần thời gian còn lại</p>'),
    ('Nếu mình đến muộn hơn giờ nhận phòng thì sao?',
     '<p>Bạn nhắn hoặc gọi báo chi nhánh trước là được, tụi mình vẫn giữ phòng cho bạn. Nếu đã quá giờ nhận phòng mà không có thông báo và không liên lạc được, Q Home có quyền <b class="key">huỷ đặt phòng, không hoàn cọc</b> và nhường phòng cho lượt đặt khác</p>'),
    ('Khi nhận phòng cần mang theo giấy tờ gì?',
     '<p>Bạn làm thủ tục tại quầy lễ tân và xuất trình một giấy tờ tuỳ thân: <b class="key">CMND, CCCD hoặc hộ chiếu</b></p>'),
    ('Khi trả phòng có kiểm tra phòng không?',
     '<p>Có. Sau khi bạn trả phòng, nhân viên sẽ kiểm tra tình trạng phòng. Nếu cơ sở vật chất bị hư hỏng hoặc mất mát, Q Home sẽ thông báo và <b class="key">tính phí bồi thường</b> vào hoá đơn cuối cùng</p>'),
  ]),
  ('so-khach-phu-thu', 'Số khách & phụ thu', [
    ('Một phòng ở được mấy người?',
     '<p>Mỗi phòng dành cho 2 khách. Phụ thu tính từ khách thứ 3, <b class="key">100.000đ/khách, tối đa thêm 1 khách</b> mỗi phòng. Bạn báo chi nhánh trước khi đến nghen</p>'),
    ('Bạn bè ghé chơi có tính phí không?',
     '<p>Bạn bè hoặc người thân ghé thăm từ 2 tiếng trở lên phụ thu <b class="key">100.000đ</b>. Ghé dưới 2 tiếng thì không tính phí</p>'),
    ('Trẻ em có tính phí không?',
     '<p>Trẻ em dưới 6 tuổi được miễn phí khi ở chung phòng với người lớn</p>'),
    ('Q Home có giường phụ không?',
     '<p>Có. Bạn báo trước khi đến để tụi mình chuẩn bị, phụ thu <b class="key">100.000đ/giường phụ</b></p>'),
  ]),
  ('noi-quy', 'Nội quy trong phòng', [
    ('Có được hút thuốc trong phòng không?',
     '<p><b class="key">Không hút thuốc trong phòng</b>. Q Home cũng không cho phép sử dụng chất kích thích hoặc các chất cấm</p>'),
    ('Có được tổ chức tiệc trong phòng không?',
     '<p>Phòng <b class="key">không dùng để tổ chức tiệc hoặc sự kiện</b> khi chưa được Q Home đồng ý. Bạn nhắn chi nhánh trước để được tư vấn</p>'),
    ('Có giờ yên tĩnh không?',
     '<p>Mỗi vị khách đến Q Home đều cần một không gian yên tĩnh để nghỉ ngơi. Bạn hạn chế tiếng ồn giúp tụi mình trong suốt thời gian lưu trú, <b class="key">đặc biệt từ 22:00 đến 08:00</b></p>'),
    ('Mang thú cưng theo được không?',
     '<p>Rất tiếc là Q Home hiện <b class="key">chưa nhận thú cưng</b></p>'),
    ('Có được mang đồ ăn, thức uống từ bên ngoài vào không?',
     '<p>Có. Bạn có thể mang theo món mình thích, chỉ cần giữ phòng sạch sẽ giúp tụi mình</p>'),
    ('Mình cần lưu ý gì để giữ phòng?',
     '<p>Bạn giữ vệ sinh chung, bảo quản đồ đạc và tránh làm hư hỏng, thất lạc cơ sở vật chất của Q Home. Mọi hư hỏng, mất mát sẽ <b class="key">tính phí bồi thường</b> khi trả phòng</p>'),
  ]),
  ('huy-phong', 'Huỷ & dời lịch', [
    ('Huỷ phòng có mất phí không?',
     '<p>Tuỳ thời điểm bạn báo huỷ so với giờ nhận phòng:</p><ul><li><b class="key">Từ 72 tiếng trở lên:</b> huỷ miễn phí, hỗ trợ dời lịch trong vòng 2 tuần tính từ ngày huỷ</li><li><b class="key">Trong vòng 48 tiếng:</b> không hoàn cọc, hỗ trợ dời lịch trong vòng 2 tuần tính từ ngày huỷ</li><li><b class="key">Trong vòng 12 tiếng:</b> không hoàn cọc và không dời lịch</li></ul>'),
    ('Mình muốn dời lịch thay vì huỷ thì sao?',
     '<p>Bạn nhắn chi nhánh càng sớm càng tốt. Báo trước giờ nhận phòng hơn 12 tiếng, bạn được dời lịch trong vòng 2 tuần. Trong vòng 12 tiếng trước giờ nhận phòng, Q Home <b class="key">không hỗ trợ dời lịch</b></p>'),
  ]),
]
FEES = [('Khách thứ 3', '100.000đ', 'tối đa thêm 1 khách'), ('Khách ghé thăm', '100.000đ', 'từ 2 tiếng trở lên'), ('Trả phòng trễ', 'Có phụ thu', 'từ 15 phút'), ('Trẻ dưới 6 tuổi', 'Miễn phí', 'ở chung với người lớn')]
CANCEL = [('Từ 72 tiếng trở lên', 'trước giờ nhận phòng', 'Huỷ miễn phí', 'Dời lịch trong 2 tuần kể từ ngày huỷ', 'ok'),
          ('Trong vòng 48 tiếng', 'trước giờ nhận phòng', 'Không hoàn cọc', 'Dời lịch trong 2 tuần kể từ ngày huỷ', 'mid'),
          ('Trong vòng 12 tiếng', 'trước giờ nhận phòng', 'Không hoàn cọc', 'Không dời lịch', 'no')]

def faq_main():
    nav = ''.join(f'<li><a href="#{cid}" data-faq-nav><span class="n">{i+1:02d}</span>{esc(name)}<small>{len(items)}</small></a></li>' for i, (cid, name, items) in enumerate(FAQ))
    fees = ''.join(f'<li><span>{a}</span><b>{b}</b><small>{c}</small></li>' for a, b, c in FEES)
    cats = []
    for i, (cid, name, items) in enumerate(FAQ):
        extra = ''
        if cid == 'huy-phong':
            extra = '<ol class="fq-timeline" aria-label="Chính sách huỷ phòng">' + ''.join(
                f'<li class="t-{k}"><span class="when"><b>{w}</b><small>{w2}</small></span><span class="what"><b>{a}</b><small>{b}</small></span></li>' for w, w2, a, b, k in CANCEL) + '</ol>'
        qs = ''.join(f'<details class="fq-item"><summary><span class="q">{esc(q)}</span><i class="pm" aria-hidden="true"></i></summary><div class="fq-a">{a}</div></details>' for q, a in items)
        cats.append(f'<section class="fq-cat" id="{cid}" aria-labelledby="{cid}-t"><header class="fq-cat-h"><span class="n">{i+1:02d}</span><h2 id="{cid}-t">{esc(name)}</h2></header>{extra}<div class="fq-items">{qs}</div></section>')
    return f"""<main class="fq">
  <section class="fq-hero">
    <div class="wrap fq-hero-in">
      <nav class="crumbs" aria-label="Vị trí trang" data-load><a href="{HOME_URL}">Trang chủ</a><span aria-hidden="true">/</span><span aria-current="page">Hỏi đáp</span></nav>
      <p class="eyebrow" data-load>Hỏi đáp · Nội quy lưu trú</p>
      <h1 class="display"><span class="line"><span>Hỏi gì,</span></span><span class="line"><span><span class="ital">Q Home cũng trả lời.</span></span></span></h1>
      <p class="lede" data-load>Những điều bạn hay thắc mắc trước khi về nhà: giờ nhận phòng, phụ thu, nội quy và chính sách huỷ</p>
      <label class="fq-search" data-load><svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M16 16l4.5 4.5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg><input type="search" id="fqSearch" placeholder="Tìm nhanh, ví dụ: thú cưng, huỷ phòng, giường phụ…" aria-label="Tìm câu hỏi"></label>
    </div>
  </section>

  <section class="fq-body">
    <div class="wrap fq-grid">
      <aside class="fq-side">
        <nav class="fq-nav" aria-label="Nhóm câu hỏi"><ul>{nav}</ul></nav>
        <div class="fq-fees" data-reveal><p class="eyebrow">Phụ thu nhanh</p><ul>{fees}</ul></div>
      </aside>
      <div class="fq-list">
        {''.join(cats)}
        <p class="fq-empty" id="fqEmpty" hidden>Chưa có câu hỏi nào khớp. Bạn thử từ khoá khác, hoặc nhắn thẳng chi nhánh để được trả lời ngay.</p>
      </div>
    </div>
  </section>

  <section class="section fq-outro">
    <div class="wrap fq-outro-in" data-reveal>
      <p class="display">Chưa thấy thông tin bạn cần? <br><em>Nhắn tụi mình nghen</em></p>
      <p class="lede">Mỗi chi nhánh đều có nhân viên hỗ trợ 24/7, nội quy lưu trú chi tiết sẽ được gửi và xác nhận trong quá trình bạn đặt phòng</p>
      <a class="btn btn-solid" href="{HOME_URL}#lien-he">Liên hệ chi nhánh {ARROW}</a>
    </div>
  </section>
</main>"""

def faq_ld():
    import re as _re
    ents = [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': _re.sub(r'<[^>]+>', ' ', a).replace('  ', ' ').strip()}} for _, _, items in FAQ for q, a in items]
    return '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': ents}, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'

def page_faq():
    body = (f'<body data-page="faq">\n{P["defs"]}\n\n{P["badge"]}\n\n{header("faq")}\n{mobile_menu("faq")}\n'
            f'{faq_main()}\n\n{footer("faq")}\n\n{CT.widget(B)}\n\n{P["toast"]}\n\n{faq_ld()}{SCRIPTS}</body>\n</html>\n')
    return head('Hỏi đáp & nội quy · Q Home Staycation', 'Giờ nhận phòng, phụ thu, nội quy và chính sách huỷ phòng tại Q Home Staycation. Câu trả lời nhanh cho những thắc mắc thường gặp.', 'faq', -1) + body

# ---------------- write ----------------
os.makedirs(f'{ROOT}/site/assets/img', exist_ok=True)
css = open(f'{ROOT}/src/base.css', encoding='utf-8').read() + open(f'{ROOT}/src/story.css', encoding='utf-8').read() + open(f'{ROOT}/src/rooms.css', encoding='utf-8').read() + open(f'{ROOT}/src/branch.css', encoding='utf-8').read() + open(f'{ROOT}/src/roomspage.css', encoding='utf-8').read() + open(f'{ROOT}/src/faq.css', encoding='utf-8').read() + open(f'{ROOT}/src/feedback.css', encoding='utf-8').read() + open(f'{ROOT}/src/admin_bridge.css', encoding='utf-8').read()
open(f'{ROOT}/site/assets/style.css', 'w', encoding='utf-8').write(css)
js = open(f'{ROOT}/src/main.js', encoding='utf-8').read().replace('/*__BRANCHES__*/[]', json.dumps(CT.js_data(B), ensure_ascii=False))
open(f'{ROOT}/site/assets/main.js', 'w', encoding='utf-8').write(js)
home, story, rooms, faq = (trim_dots(x) for x in (page_home(), page_story(), page_rooms(), page_faq()))
open(f'{ROOT}/site/index.html', 'w', encoding='utf-8').write(home)
open(f'{ROOT}/site/cau-chuyen.html', 'w', encoding='utf-8').write(story)
open(f'{ROOT}/site/phong.html', 'w', encoding='utf-8').write(rooms)
open(f'{ROOT}/site/faq.html', 'w', encoding='utf-8').write(faq)
branch_pages = [(b['slug'] + '.html', trim_dots(page_branch(i)), None) for i, b in enumerate(B)]
# nội dung hiệu lực cho trang quản trị + danh sách trang
os.makedirs(f'{ROOT}/site/admin', exist_ok=True)
json.dump(C, open(f'{ROOT}/site/admin/content.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump([{'key': 'home', 'file': 'index.html', 'name': 'Trang chủ'}, {'key': 'story', 'file': 'cau-chuyen.html', 'name': 'Câu chuyện'}, {'key': 'rooms', 'file': 'phong.html', 'name': 'Phòng'}, {'key': 'faq', 'file': 'faq.html', 'name': 'Hỏi đáp'}] +
          [{'key': b['slug'], 'file': b['slug'] + '.html', 'name': b['name'], 'branch': i} for i, b in enumerate(B)],
          open(f'{ROOT}/site/admin/pages.json', 'w', encoding='utf-8'), ensure_ascii=False)
# sơ đồ web cho Google
import datetime as _dt
_today = _dt.date.today().isoformat()
_urls = ['/', '/phong', '/cau-chuyen', '/faq'] + ['/' + b['slug'] for b in B]
open(f'{ROOT}/site/sitemap.xml', 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{SITE_URL}{u}</loc><lastmod>{_today}</lastmod></url>\n' for u in _urls) + '</urlset>\n')
open(f'{ROOT}/site/robots.txt', 'w', encoding='utf-8').write(f'User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: {SITE_URL}/sitemap.xml\n')
# chuyển hướng link trang chi nhánh cũ khi đổi tên chi nhánh (vd ba-thang-hai.html -> 3-2.html)
_cur = [b['slug'] for b in B]
_redir = []
for x in json.load(open(f'{ROOT}/src/branches.json', encoding='utf-8')):
    o = CT.slugify(x['name'])
    if o in _cur: continue
    # tìm chi nhánh hiện tại cùng số điện thoại (định danh không đổi khi đổi tên)
    hit = next((b for b in B if b['phone'] == re.sub(r'\D', '', x['phone'])), None)
    if hit: _redir.append(f'/{o}.html  /{hit["slug"]}.html  301')
if 'ba-thang-hai' in _cur: _redir += ['/3-2.html  /ba-thang-hai.html  301', '/3-2  /ba-thang-hai.html  301']
open(f'{ROOT}/site/_redirects', 'w', encoding='utf-8').write('\n'.join(_redir) + ('\n' if _redir else ''))
# xoá trang chi nhánh cũ không còn dùng
keep = {'index.html', 'cau-chuyen.html', 'phong.html', 'faq.html'} | {n for n, _, _ in branch_pages}
for f in os.listdir(f'{ROOT}/site'):
    if f.endswith('.html') and f not in keep: os.remove(f'{ROOT}/site/{f}')
for name, html, _ in branch_pages: open(f'{ROOT}/site/{name}', 'w', encoding='utf-8').write(html)

# preview for Artifact: strip document wrapper from home
IS_NETLIFY = bool(os.environ.get('NETLIFY'))
pv = home
pv = pv.replace('<!doctype html>\n<html lang="vi">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n', '')
pv = pv.replace('</head>\n<body data-page="home">', '<div hidden></div>').replace('</body>\n</html>\n', '')
pv = pv.replace('<div hidden></div>', '<script>document.body.dataset.page="home"</script>')
pv = pv.replace('<title>Q Home Staycation</title>\n', '<title>Q Home Staycation</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n', 1)
if not IS_NETLIFY: open(f'{ROOT}/index.html', 'w', encoding='utf-8').write(pv)
print('built', len(home), len(story), len(css), len(js))

# ---------------- standalone (mỗi trang 1 file, tự chứa CSS/JS/ảnh) ----------------
import base64
def inline(html, keep):
    with open(f'{ROOT}/site/assets/fonts/1FTV-HF-Gesco.ttf', 'rb') as font:
        font_data = base64.b64encode(font.read()).decode()
    css_inl = css.replace('url("fonts/1FTV-HF-Gesco.woff2") format("woff2"),', '').replace('url("fonts/1FTV-HF-Gesco.ttf")', f'url("data:font/ttf;base64,{font_data}")')
    def sub(mo):
        f = mo.group(1)
        return 'url("data:image/webp;base64,' + base64.b64encode(open(f'{ROOT}/site/assets/img/{f}', 'rb').read()).decode() + '")'
    css_inl = re.sub(r'url\("img/([\w/]+\.webp)"\)', sub, css_inl)
    html = re.sub(r'url\("assets/img/([\w/]+\.webp)"\)', sub, html)
    html = html.replace('<link rel="stylesheet" href="assets/style.css">', '<style>\n' + css_inl + '\n</style>')
    html = html.replace('<script src="assets/main.js"></script>', '<script>\n' + js.replace('</script', '<\\/script') + '\n</script>')
    assert 'assets/style.css' not in html and 'assets/main.js' not in html
    return html
os.makedirs(f'{ROOT}/export', exist_ok=True)
for name, html, keep in ([] if IS_NETLIFY else [('index.html', home, None), ('cau-chuyen.html', story, None), ('phong.html', rooms, None), ('faq.html', faq, None)] + branch_pages):
    open(f'{ROOT}/export/{name}', 'w', encoding='utf-8').write(inline(html, keep))
print('standalone ok')
