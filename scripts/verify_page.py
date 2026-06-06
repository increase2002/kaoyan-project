import urllib.request
import re

req = urllib.request.Request('http://127.0.0.1:8001/', headers={'Cache-Control': 'no-cache'})
resp = urllib.request.urlopen(req, timeout=10)
html = resp.read().decode('utf-8')

print(f'Page size: {len(html)} bytes\n')

# 1. options
options = re.findall(r'<option', html)
print(f'[1] option tags total: {options}')

# 2. studyType select
idx = html.find('studyType')
print(f'\n[2] studyType at: {idx}')
if idx > 0:
    print(html[idx:idx+400])

# 3. initCheckboxItems
idx2 = html.find('initCheckboxItems')
print(f'\n[3] initCheckboxItems at: {idx2}')

# 4. levelGroup
idx3 = html.find('levelGroup')
print(f'\n[4] levelGroup at: {idx3}')
if idx3 > 0:
    print(html[idx3:idx3+300])

# 5. provinceGroup
idx4 = html.find('provinceGroup')
print(f'\n[5] provinceGroup at: {idx4}')

# 6. loadProvinces
idx5 = html.find('loadProvinces')
print(f'\n[6] loadProvinces at: {idx5}')
