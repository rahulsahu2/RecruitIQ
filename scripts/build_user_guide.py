"""Generate the printable standalone guide from the maintained Markdown source."""
from html import escape
from pathlib import Path
import base64
import re
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def jpeg_size(raw):
    """Reserve lazy-image space so loading screenshots cannot move section anchors."""
    if not raw.startswith(b'\xff\xd8'):
        raise ValueError('Guide image is not JPEG')
    pos = 2
    while pos < len(raw):
        if raw[pos] != 0xff:
            raise ValueError('Invalid JPEG marker')
        while raw[pos] == 0xff:
            pos += 1
        marker = raw[pos]; pos += 1
        if marker in (0xd8, 0xd9) or 0xd0 <= marker <= 0xd7:
            continue
        length = int.from_bytes(raw[pos:pos+2], 'big')
        if marker in (0xc0, 0xc1, 0xc2):
            return int.from_bytes(raw[pos+5:pos+7], 'big'), int.from_bytes(raw[pos+3:pos+5], 'big')
        pos += length
    raise ValueError('No JPEG image dimensions')


def inline(value):
    value = escape(value, quote=True)
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', value)


def build():
    source = (ROOT / 'USER_GUIDE.md').read_text(encoding='utf-8')
    lines = source.splitlines()
    blocks, toc = [], []
    paragraph, listing, in_section = [], None, False
    images = []

    def flush():
        nonlocal listing
        if paragraph:
            blocks.append('<p>' + inline(' '.join(paragraph)) + '</p>')
            paragraph.clear()
        if listing:
            blocks.append('</' + listing + '>')
            listing = None

    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            flush()
        elif line.startswith('# '):
            flush(); blocks.append('<h1>' + inline(line[2:]) + '</h1>')
        elif line.startswith('## '):
            flush()
            if in_section:
                blocks.append('</section>')
            number = len(toc) + 1
            title = line[3:]
            toc.append((f'section-{number}', title))
            blocks.append(f'<section id="section-{number}" aria-labelledby="heading-{number}"><h2 id="heading-{number}">{inline(title)}</h2>')
            in_section = True
        elif line.startswith('### '):
            flush(); blocks.append('<h3>' + inline(line[4:]) + '</h3>')
        elif line.startswith('!['):
            flush()
            match = re.fullmatch(r'!\[(.+)\]\((static/guide-images/[a-z-]+\.jpg)\)', line)
            if not match:
                raise ValueError('Invalid guide screenshot reference')
            caption, relative = match.groups()
            image = ROOT / relative
            if not image.is_file():
                raise FileNotFoundError(image)
            raw = image.read_bytes()
            width, height = jpeg_size(raw)
            data = base64.b64encode(raw).decode('ascii')
            caption = f'Figure {len(images)+1} ' + re.sub(r'^Figure \d+ ', '', caption)
            blocks.append(f'<figure><img loading="lazy" width="{width}" height="{height}" src="data:image/jpeg;base64,'+data+'" alt="'+escape(caption,quote=True)+'"><figcaption>'+inline(caption)+'</figcaption><button class="expand-shot" type="button" aria-label="Enlarge '+escape(caption,quote=True)+'">Enlarge screenshot</button></figure>')
            images.append(relative)
        elif line.startswith('|'):
            flush()
            records = []
            while index < len(lines) and lines[index].strip().startswith('|'):
                records.append([cell.strip() for cell in lines[index].strip().strip('|').split('|')])
                index += 1
            if len(records) < 2 or not all(re.fullmatch(r':?-+:?', cell) for cell in records[1]):
                raise ValueError('Invalid Markdown table')
            headers, rows = records[0], records[2:]
            if not all(len(row) == len(headers) for row in rows):
                raise ValueError('Inconsistent table column count')
            blocks.append('<div class="table-scroll" tabindex="0" aria-label="Scrollable reference table"><table><thead><tr>' + ''.join('<th scope="col">'+inline(cell)+'</th>' for cell in headers) + '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+inline(cell)+'</td>' for cell in row)+'</tr>' for row in rows)+'</tbody></table></div>')
            continue
        elif re.match(r'^\d+\. ', line) or line.startswith('- '):
            kind = 'ol' if re.match(r'^\d+\. ', line) else 'ul'
            if paragraph or (listing and listing != kind):
                flush()
            if not listing:
                blocks.append('<' + kind + '>'); listing = kind
            blocks.append('<li>' + inline(re.sub(r'^(?:\d+\.|-) ', '', line)) + '</li>')
        else:
            if listing:
                flush()
            paragraph.append(line)
        index += 1
    flush()
    if in_section:
        blocks.append('</section>')
    if len(toc) != 30:
        raise ValueError(f'Expected 30 documented sections, got {len(toc)}')
    if len(images) != len(set(images)):
        raise ValueError('A screenshot is referenced more than once')

    html = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RecruitIQ Complete User and Administration Guide</title>
<style>
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#fff;color:#202c3a;font:16px/1.65 system-ui,Arial,sans-serif}
a{color:#174d8a}button,input{font:inherit}button,.action{border:1px solid #b6c5d4;border-radius:5px;background:white;padding:8px 12px;color:#174d8a;text-decoration:none;cursor:pointer}
header{padding:18px 28px;background:#f3f6f9;display:flex;flex-wrap:wrap;gap:12px;align-items:center}header a:first-child{margin-right:auto}.layout{max-width:1440px;margin:auto;display:grid;grid-template-columns:280px minmax(0,1fr);gap:40px;padding:32px}
nav{position:sticky;top:16px;max-height:calc(100vh - 32px);overflow:auto;padding-right:12px;font-size:14px}nav h2{font-size:18px;margin:0 0 12px;color:black}nav a{display:block;padding:6px 0;text-decoration:none}nav a[hidden]{display:none}nav a:hover{text-decoration:underline}
main{min-width:0;max-width:940px}h1,h2,h3{color:#000;line-height:1.28}h1{font-size:34px;margin:0 0 24px}h2{font-size:25px;margin:38px 0 15px}h3{font-size:20px;margin:26px 0 10px}p{margin:0 0 16px}li{margin:8px 0}section{scroll-margin-top:24px}section[hidden]{display:none}input{width:100%;padding:9px;border:1px solid #aebccd;border-radius:4px;margin-bottom:12px}
.table-scroll{overflow-x:auto;margin:22px 0}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.5}th,td{border:1px solid #d9d9d9;padding:12px;vertical-align:middle;text-align:left}th{background:#1c3f63;color:white;font-weight:650}tbody tr:nth-child(even){background:#f4f7fa}th:first-child{width:25%}.status{min-height:24px;font-size:13px;color:#42566c}.skip{position:absolute;left:-10000px}.skip:focus{left:12px;top:12px;background:#fff;padding:12px;z-index:2}
figure{margin:28px 0;break-inside:avoid}figure img{display:block;width:100%;height:auto;border:1px solid #d9d9d9;border-radius:4px}figcaption{font-size:14px;line-height:1.5;margin-top:9px;color:#42566c}
.expand-shot{font-size:13px;margin-top:7px}dialog{width:96vw;max-width:1500px;max-height:96vh;padding:15px;border:1px solid #b6c5d4;border-radius:6px}dialog::backdrop{background:#0009}dialog img{display:block;width:100%;height:auto}dialog p{margin:10px 0 0}dialog button{float:right;margin-bottom:10px}@media print{.expand-shot,dialog{display:none!important}}
@media(max-width:850px){.layout{display:block;padding:20px}nav{position:static;max-height:320px;margin-bottom:30px}h1{font-size:29px}header{padding:16px}}
@media print{@page{size:Letter;margin:.7in}body{font:11pt/1.45 Arial,sans-serif;color:#000}header,nav,.skip{display:none}.layout{display:block;padding:0}main{max-width:none}section[hidden]{display:block!important}h1{font-size:23pt}h2{font-size:17pt;break-after:avoid}h3{font-size:13pt;break-after:avoid}p,li{orphans:3;widows:3}.table-scroll{overflow:visible;margin:12pt 0}table{font-size:9.5pt}thead{display:table-header-group}th{background:#edf1f5;color:black}th,td{padding:7pt;border:1px solid #d9d9d9}tr{break-inside:avoid}a{color:#000;text-decoration:none}}
</style></head><body><a class="skip" href="#manual">Skip to guide</a>
<header><a href="/">RecruitIQ application</a><a class="action" href="/user-guide">Download editable Markdown</a><a class="action" href="/user-guide/view" download="RecruitIQ_Complete_User_Guide.html">Download this guide</a><a class="action" href="/user-guide/package">Download offline package</a><button type="button" id="printGuide">Print or save as PDF</button></header>
<div class="layout"><nav aria-label="Guide sections"><h2>Find a feature</h2><label for="guideSearch">Search the guide</label><input id="guideSearch" type="search" placeholder="Try followups or joining"><p class="status" id="searchResult" aria-live="polite"></p>'''
    html += ''.join(f'<a href="#{identifier}" data-guide-link="{identifier}">{inline(title)}</a>' for identifier,title in toc)
    html += '</nav><main id="manual">' + '\n'.join(blocks) + '''</main></div><dialog id="shotViewer" aria-label="Full size screenshot"><button id="closeShot" type="button">Close screenshot</button><img id="shotImage" alt=""><p id="shotCaption"></p></dialog>
<script>
document.querySelectorAll('.expand-shot').forEach(button=>button.onclick=()=>{
 const figure=button.closest('figure'),image=figure.querySelector('img');
 document.getElementById('shotImage').src=image.src;document.getElementById('shotImage').alt=image.alt;
 document.getElementById('shotCaption').textContent=figure.querySelector('figcaption').textContent;
 document.getElementById('shotViewer').showModal();
});
document.getElementById('closeShot').onclick=()=>document.getElementById('shotViewer').close();
document.getElementById('printGuide').onclick=async()=>{
 const images=[...document.querySelectorAll('figure img')];images.forEach(img=>img.loading='eager');
 await Promise.all(images.map(img=>img.decode().catch(()=>{})));window.print();
};
window.addEventListener('beforeprint',()=>document.querySelectorAll('figure img').forEach(img=>img.loading='eager'));
document.getElementById('guideSearch').oninput=event=>{
 const query=event.target.value.trim().toLowerCase();let count=0;
 document.querySelectorAll('main section').forEach(section=>{
  const show=!query||section.textContent.toLowerCase().includes(query);section.hidden=!show;if(show)count++;
  document.querySelector('[data-guide-link="'+section.id+'"]').hidden=!show;
 });
 document.getElementById('searchResult').textContent=query?count+' matching sections':'30 sections';
};
document.getElementById('searchResult').textContent='30 sections';
</script></body></html>'''
    (ROOT / 'static' / 'user-guide.html').write_text(html, encoding='utf-8')
    with ZipFile(ROOT/'static'/'guide-package.zip','w',ZIP_DEFLATED) as package:
        package.write(ROOT/'USER_GUIDE.md','USER_GUIDE.md')
        package.write(ROOT/'static'/'user-guide.html','RecruitIQ_Complete_User_Guide.html')
        for relative in images:
            package.write(ROOT/relative, relative)
    print(f'Generated 30 sections with {len(images)} embedded screenshots from {len(source.split())} words')


if __name__ == '__main__':
    build()
