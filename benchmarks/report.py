"""Aggregate complete pairs and validate token accounting."""
from pathlib import Path
import json,statistics,sys
rows=list(map(json.loads,Path(__file__).with_name(sys.argv[1] if len(sys.argv)>1 else 'trials.jsonl').read_text().splitlines()))
forms="expected" in rows[0]
count=6 if forms else 8
assert len(rows)==2*count
for row in rows:
    for field in ('input','output','total'):
        assert row[field] == sum(t[field] for t in row['turns'])
    assert row['total']==row['input']+row['output']
    assert 0 < row['inference_seconds'] <= row['seconds']
    key=row['expected'] if forms else ['2-1','0-2','3-0','1-2','2-0','1-1','0-2','3-0'][row['task']]
    assert row['success']==(row['result']==key)
for first,second in zip(rows[::2],rows[1::2]):
    assert first['task']==second['task'] and first['tool']!=second['tool']
    if len(sys.argv)>1 and sys.argv[1]=='control.jsonl':
        for a,b in zip(first['turns'],second['turns'],strict=True):
            assert a['prompt']==b['prompt'] and a['answer']==b['answer']
for tool in ('Retina','agent-browser'):
    group=[r for r in rows if r['tool']==tool]
    assert sorted(r['task'] for r in group)==list(range(count))
    success=sum(r['success'] for r in group)
    seconds=sum(r['seconds'] for r in group)
    cost=seconds*.2/3600
    elapsed=[r['seconds']-r['inference_seconds'] for r in group]
    print(tool,success,*(sum(r[k] for r in group) for k in ('input','output','total')),
          round(seconds,3),round(sum(elapsed),3),round(statistics.median(elapsed),3),
          f'{cost:.6f}', f'{cost/success:.6f}' if success else 'n/a')
    print('selected', [r['result'] for r in group])
