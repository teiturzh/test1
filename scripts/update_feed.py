#!/usr/bin/env python3
"""Refresh the embedded podcast catalog without changing the player or saved positions."""
import json, re, sys, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from email.utils import parsedate_to_datetime

FEED = 'https://kvf.fo/podcast/89097/feed.xml'
INDEX = Path('index.html')
NS = {'itunes': 'http://www.itunes.com/dtds/podcast-1.0.dtd'}
request = urllib.request.Request(FEED, headers={'User-Agent': 'LeitissteinPersonalPlayer/1.0 (RSS reader)', 'Accept': 'application/rss+xml, application/xml, text/xml, */*'})
with urllib.request.urlopen(request, timeout=40) as response:
    data = response.read()
root = ET.fromstring(data)
new = []
for item in root.findall('./channel/item'):
    def text(tag): return (item.findtext(tag) or '').strip()
    enclosure = item.find('enclosure')
    if enclosure is None or not enclosure.get('url'): continue
    try: date = parsedate_to_datetime(text('pubDate')).strftime('%d.%m.%Y')
    except (ValueError, TypeError): date = ''
    title = text('title')
    img = item.find('itunes:image', NS)
    url = enclosure.get('url')
    guid = text('guid') or url
    new.append(dict(title=title, display=re.sub(r'^LEITISSTEIN\s+[0-9.]+\s*', '', title).strip(' ()') or 'Solo-sending', date=date, year=date[-4:] if date else '', duration=item.findtext('itunes:duration', default='', namespaces=NS) or '', description=text('description'), url=url, image=img.get('href') if img is not None else '', id=guid))
if not new: sys.exit('Feed had no playable episodes; keeping previous index.html')
page = INDEX.read_text(encoding='utf-8')
match = re.search(r'const episodes=(\[.*?\]);\s*\n\(\(\)=>', page, re.S)
if not match: sys.exit('Episode catalog marker not found; refusing to overwrite index.html')
old = json.loads(match.group(1))
# Keep historical episodes if the RSS feed only includes a rolling window.
by_id = {e['id']: e for e in old}
for e in new: by_id[e['id']] = e
merged = list(by_id.values())
# New feed items first; retain older entries afterwards.
order = [e['id'] for e in new] + [e['id'] for e in old if e['id'] not in {x['id'] for x in new}]
merged = [by_id[i] for i in dict.fromkeys(order)]
updated = json.dumps(merged, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
newpage = page[:match.start(1)] + updated + page[match.end(1):]
if newpage != page:
    INDEX.write_text(newpage, encoding='utf-8')
print(f'RSS: {len(new)} episodes; app catalog: {len(merged)} episodes; changed: {newpage != page}')
