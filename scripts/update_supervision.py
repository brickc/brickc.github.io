"""Extract the PhD and postdoc supervision sections from the CV (.docx) into _includes/supervision.html.

Usage: python3 scripts/update_supervision.py CV.docx [_includes/supervision.html]

Takes the tables under the "PhD Supervision" and "Postdoc Supervision" headings. A row whose
only cell is a label (e.g., "Completed") becomes a subheading. Email links are dropped, keeping
the name. Exits with an error, leaving the existing file untouched, if the result looks wrong.
"""
import re, subprocess, sys
from bs4 import BeautifulSoup

SECTIONS = [('PhD Supervision', 'PhD students'), ('Postdoc Supervision', 'Postdocs')]
MIN_ROWS = 3

cv = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else '_includes/supervision.html'

html = subprocess.run(['pandoc', cv, '-f', 'docx', '-t', 'html', '--wrap=none'],
                      capture_output=True, text=True, check=True).stdout
nodes = [n for n in BeautifulSoup(html, 'html.parser').children if getattr(n, 'name', None)]


def heading_index(title):
    for k, n in enumerate(nodes):
        if n.name != 'table' and n.get_text(' ', strip=True).lower() == title.lower():
            return k
    sys.exit(f'Could not find the "{title}" heading in the CV. Was it renamed?')


def cell_html(cell):
    for a in cell.find_all('a', href=True):
        if a['href'].startswith('mailto:'):
            a.unwrap()
    inner = cell.decode_contents().strip()
    # "Name: topic" -> italicize the topic, like the grants list
    m = re.match(r'(.*?</a>|[^:<]+):\s*(.+)$', inner, re.S)
    return f'{m.group(1)}: <em>{m.group(2).strip()}</em>' if m else inner


parts, n_rows = [], 0
for title, label in SECTIONS:
    k = heading_index(title)
    tables = []
    for n in nodes[k + 1:]:
        if n.name == 'table':
            tables.append(n)
        else:
            break
    if not tables:
        sys.exit(f'No table found under "{title}".')
    parts.append(f'<h3>{label}</h3>')
    for table in tables:
        for tr in table.find_all('tr'):
            cells = [c for c in tr.find_all(['td', 'th'])]
            texts = [c.get_text(' ', strip=True) for c in cells]
            if not any(texts):
                continue
            if len(cells) == 1 or not texts[1]:      # a label row, e.g. "Completed"
                sub = texts[0]
                if title.startswith('PhD') and 'phd' not in sub.lower():
                    sub += ' PhDs'                   # "Completed" -> "Completed PhDs"
                parts.append(f'<h3>{sub}</h3>')
                continue
            parts.append(f'<p>{texts[0]} {cell_html(cells[1])}</p>')
            n_rows += 1

if n_rows < MIN_ROWS:
    sys.exit(f'Only {n_rows} supervision rows found (expected at least {MIN_ROWS}); not updating.')

with open(out, 'w', encoding='utf-8') as f:
    f.write('<!-- Generated from the CV by scripts/update_supervision.py. Do not edit by hand; '
            'edits are overwritten on the next CV sync. -->\n<div class="supervision">\n'
            + '\n'.join(parts) + '\n</div>\n')
print(f'Wrote {n_rows} supervision rows to {out}')
