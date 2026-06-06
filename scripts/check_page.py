import urllib.request

req = urllib.request.Request(
    'http://127.0.0.1:8001/',
    headers={'Cache-Control': 'no-cache', 'Pragma': 'no-cache'}
)
resp = urllib.request.urlopen(req, timeout=10)
content = resp.read().decode('utf-8')

# 检查学制下拉框
import re
study_match = re.search(r'<select id="studyType".*?</select>', content, re.DOTALL)
if study_match:
    print('[OK] studyType select found:')
    print(study_match.group(0)[:300])
else:
    print('[FAIL] studyType select NOT found')

# 检查省份checkbox
province_match = re.search(r'id="provinceGroup".*?</div>\s*</div>', content, re.DOTALL)
if province_match:
    print('\n[OK] provinceGroup found')
    snippet = province_match.group(0)[:200]
    print(snippet)
else:
    print('\n[FAIL] provinceGroup NOT found')

print(f'\nTotal page size: {len(content)} bytes')
