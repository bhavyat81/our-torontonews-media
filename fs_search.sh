#!/usr/bin/env bash
# fs_search.sh "query"  -> lists Freesound CC0 results: id | name | duration | page
q="$1"
curl -s -A "Mozilla/5.0" -G "https://freesound.org/search/" --data-urlencode "q=$q" --data-urlencode 'f=license:"Creative Commons 0"' -o /tmp/fs.html
python3 - <<'PY'
import re,html
s=open('/tmp/fs.html',encoding='utf-8',errors='ignore').read()
for m in re.finditer(r'href="(/people/[^/]+/sounds/(\d+)/)"[^>]*>([^<]{2,120})</a>', s):
    print(m.group(2),'|',html.unescape(m.group(3)).strip(),'| https://freesound.org'+m.group(1))
PY
