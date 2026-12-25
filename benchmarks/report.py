"""Aggregate complete pairs and validate token accounting."""
from pathlib import Path
import json,statistics,sys
rows=list(map(json.loads,Path(__file__).with_name(sys.argv[1] if len(sys.argv)>1 else 'trials.jsonl').read_text().splitlines()))
assert len(rows)==16
for row in rows:
    assert row['total']==row['input']+row['output']==sum(t['total'] for t in row['turns'])
    assert row['success']==(row['result']==['2-1','0-2','3-0','1-2','2-0','1-1','0-2','3-0'][row['task']])
for tool in ('Retina','agent-browser'):
    group=[r for r in rows if r['tool']==tool]
    assert sorted(r['task'] for r in group)==list(range(8))
    success=sum(r['success'] for r in group)
    seconds=sum(r['seconds'] for r in group)
    cost=seconds*.2/3600
    elapsed=[r['seconds']-r['inference_seconds'] for r in group]
    print(tool,success,*(sum(r[k] for r in group) for k in ('input','output','total')),
          round(seconds,3),round(sum(elapsed),3),round(statistics.median(elapsed),3),
          f'{cost:.6f}', f'{cost/success:.6f}' if success else 'n/a')
    print('selected', [r['result'] for r in group])
