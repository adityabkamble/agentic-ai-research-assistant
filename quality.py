import re, textwrap, time

def with_retries(fn, attempts=3, delay=0.5):
    last = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:
            last = e
            if i < attempts - 1:
                time.sleep(delay * (2 ** i))
    raise last

def validate_citations(report, sources):
    cited = sorted({int(n) for n in re.findall(r'\[(\d+)\]', report or '')})
    valid = [n for n in cited if 1 <= n <= len(sources)]
    invalid = [n for n in cited if n not in valid]
    cleaned = report or ''
    for n in invalid:
        cleaned = cleaned.replace(f'[{n}]', '')
    return cleaned, {'cited': cited, 'valid': valid, 'invalid': invalid, 'source_count': len(sources), 'coverage': (len(valid) / len(sources) if sources else 0)}

def _esc(s):
    return s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')

def make_pdf(title, body):
    lines = [title, '']
    for para in (body or '').splitlines():
        lines.extend(textwrap.wrap(para, 95) or [''])
    pages = [lines[i:i+45] for i in range(0, len(lines), 45)] or [['']]
    objects = []
    def add(obj): objects.append(obj); return len(objects)
    font_id = add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    page_ids = []
    for page in pages:
        stream = 'BT /F1 11 Tf 50 800 Td 14 TL ' + ' '.join(f'({_esc(line.encode("latin-1", "replace").decode("latin-1"))}) Tj T*' for line in page) + ' ET'
        content_id = add(f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream')
        page_ids.append((content_id, None))
    pages_id_placeholder = len(objects) + len(page_ids) + 1
    real_page_ids = []
    for content_id, _ in page_ids:
        real_page_ids.append(add(f'<< /Type /Page /Parent {pages_id_placeholder} 0 R /MediaBox [0 0 595 842] /Contents {content_id} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>'))
    pages_id = add('<< /Type /Pages /Kids [' + ' '.join(f'{i} 0 R' for i in real_page_ids) + f'] /Count {len(real_page_ids)} >>')
    catalog_id = add(f'<< /Type /Catalog /Pages {pages_id} 0 R >>')
    out = '%PDF-1.4\n'; offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out.encode('latin-1')))
        out += f'{i} 0 obj\n{obj}\nendobj\n'
    xref = len(out.encode('latin-1'))
    out += f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'
    for off in offsets:
        out += f'{off:010d} 00000 n \n'
    out += f'trailer\n<< /Size {len(objects)+1} /Root {catalog_id} 0 R >>\nstartxref\n{xref}\n%%EOF'
    return out.encode('latin-1')
