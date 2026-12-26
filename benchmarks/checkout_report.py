import json,statistics as st,sys
data=list(map(json.loads,open(sys.argv[1])))
assert len(data)==104
for mode in ['labels','refs','choose']:
 for tool in ['Retina','agent-browser']:
  rows=[r for r in data if r['mode']==mode and r['tool']==tool]
  assert len(rows)==(12 if mode=='choose' else 20)
  print(mode,tool,sum(r['success'] for r in rows), 'median ms',round(st.median(r['seconds'] for r in rows)*1000,2),'total s',round(sum(r['seconds'] for r in rows),3),'in,out',*[sum((r['model'] or {}).get(k,0) for r in rows) for k in ['input','output']])
