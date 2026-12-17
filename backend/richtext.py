"""Small text format used by page content: '## ' headings, '- ' lists, **bold** and [text](/page/) links."""
import re
from html import escape

LINK = re.compile(r'\[([^\]]+)\]\((/(?!/)[^)\s]*|https://[^)\s]+)\)')
BOLD = re.compile(r'\*\*([^*]+)\*\*')

def blocks(text):
    """Yields (kind, value): h2, p with a string, ul with a list of strings."""
    marked = text.startswith('## ') or '\n## ' in text
    for part in text.split('\n\n'):
        part = part.strip()
        if not part:
            continue
        lines = part.split('\n')
        if part.startswith('## '):
            yield 'h2', part[3:].strip()
        elif all(line.startswith('- ') for line in lines):
            yield 'ul', [line[2:].strip() for line in lines]
        elif not marked and len(part) < 90 and '. ' not in part:
            yield 'h2', part  # older texts have no heading marks
        else:
            yield 'p', part

def inline(text, prefix=''):
    html = BOLD.sub(r'<strong>\1</strong>', escape(text, quote=False))
    def link(match):
        href = match[2]
        if href.startswith('/'):
            href = prefix + href
        return f'<a href="{escape(href)}">{match[1]}</a>'
    return LINK.sub(link, html)

def to_html(text, prefix=''):
    out = []
    for kind, value in blocks(text):
        if kind == 'ul':
            out.append('<ul>' + ''.join(f'<li>{inline(item, prefix)}</li>' for item in value) + '</ul>')
        else:
            out.append(f'<{kind}>{inline(value, prefix)}</{kind}>')
    return ''.join(out)
