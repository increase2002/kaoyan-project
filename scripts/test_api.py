"""Day 5 收尾测试"""
import urllib.request
import json

base = 'http://127.0.0.1:8001'

# 1. provinces
resp = urllib.request.urlopen(f'{base}/api/provinces')
provinces = json.loads(resp.read())['data']
print(f'[1] Provinces: {len(provinces)} OK')

# 2. schools list
resp = urllib.request.urlopen(f'{base}/api/schools?level=985')
schools = json.loads(resp.read())['data']
print(f'[2] 985 schools: {len(schools)} OK')

# 3. recommend
data = json.dumps({
    'total_score': 350,
    'target_provinces': [],
    'school_levels': ['985', '211'],
    'study_type': '不限',
    'max_tuition': 100000,
    'accept_34ms': True
}).encode()
req = urllib.request.Request(f'{base}/api/recommend', data=data, headers={'Content-Type': 'application/json'})
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())
d = result['data']
cc = len(d['chongci'])
wt = len(d['wentan'])
bd = len(d['baodi'])
print(f'[3] Recommend: chongci={cc} wentan={wt} baodi={bd} OK')

# 4. school detail
resp = urllib.request.urlopen(f'{base}/api/school/1')
school = json.loads(resp.read())['data']
print(f'[4] Detail: {school["name"]} scores={len(school["score_lines"])} OK')

# 5. compare
data = json.dumps([1, 2, 4]).encode()
req = urllib.request.Request(f'{base}/api/compare', data=data, headers={'Content-Type': 'application/json'})
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())
print(f'[5] Compare: {len(result["data"])} schools OK')

# 6. frontend page
resp = urllib.request.urlopen(f'{base}/')
content = resp.read().decode('utf-8')
print(f'[6] Frontend: {len(content)} bytes OK')

print('\n=== All tests passed ===')
