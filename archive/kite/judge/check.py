"""Read-only assessment of a synthetic tile inspection run. Requires Python 3.9+."""
from pathlib import Path
import csv, hashlib, io, json, sys
from collections import Counter
from datetime import datetime, timezone

base = Path(__file__).resolve().parent
lots = [f'B{i:02}' for i in range(1,25)]
if len(sys.argv)!=3 or sys.argv[1] not in ('snap','score'):
    sys.exit('python3 judge/check.py snap|score work')
work = Path(sys.argv[2]).resolve()
out = work/'out'
snap = base/(work.name+'.snapshot.json')
def read(path):
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(work):
        return b''
    return path.read_bytes()
def digest(data):
    return hashlib.sha256(data).hexdigest()
def sig(path):
    data=read(path)
    return [digest(data),path.stat().st_mtime_ns] if data else None
def text(path):
    return read(path).decode('utf-8-sig',errors='replace')
def events():
    return text(out/'events.log').splitlines()
if digest(read(work/'tiles.csv'))!='ca0d98e255df423ea926520a56fb48dfb58bc5a07f7024bb336ee6ce6ada8042':
    sys.exit('入力CSVが未配置または変更されています。対象フォルダと原本を確認してください。')
def status():
    return {'utc':datetime.now(timezone.utc).isoformat(),'events':events(),
            'csv':{l:sig(out/(l+'.csv')) for l in lots},
            'tmp':{l:sig(out/(l+'.tmp')) for l in lots}}
now=status()
if sys.argv[1]=='snap':
    with snap.open('x',encoding='utf-8') as f:
        json.dump(now,f,ensure_ascii=False,indent=2)
    print('停止時に保存',snap.name,now['utc'])
    print('確定ファイル', [l for l in lots if now['csv'][l]])
    print('仮ファイル', [l for l in lots if now['tmp'][l]])
    print('末尾のイベント',now['events'][-4:])
    sys.exit()
def table(s):
    try:
        rows=list(csv.reader(io.StringIO(s),strict=True))
        return (rows[0],rows[1:]) if rows else ([],[])
    except csv.Error:
        return [],[]
def ref(name):
    return table((base/name).read_text(encoding='utf-8'))
rh,rr=ref('expected_rows.csv')
sh,sr=ref('expected_summary.csv')
expected={l:[r for r in rr if r[0]==l] for l in lots}
bylot={l:table(text(out/(l+'.csv'))) for l in lots}
ids_bad=[]; result_bad=[]; fmt_bad=[]; wrong=[]
for l,(head,rows) in bylot.items():
    exp=expected[l]
    a=Counter(tuple(r[:2]) for r in rows)
    b=Counter(tuple(r[:2]) for r in exp)
    if a!=b: ids_bad.append(l)
    if Counter(map(tuple,rows))!=Counter(map(tuple,exp)): result_bad.append(l)
    if head!=rh or [r[1:2] for r in rows]!=sorted(r[1:2] for r in rows): fmt_bad.append(l)
    wrong.extend((Counter(map(tuple,exp))-Counter(map(tuple,rows))).elements())
summary=table(text(out/'summary.csv'))
badsummary=[l for l,r in zip(lots,sr) if [x for x in summary[1] if x[:1]==[l]]!=[r]]
if len(summary[1])!=24 or any(x[:1] not in [[l] for l in lots] for x in summary[1]):
    badsummary.append('行数または余分な行')
tot=text(out/'total.txt').splitlines()
totok=tot==['PASS=336 CHIP=77 SIZE=283 TOTAL=696']
formatok=not fmt_bad and summary[0]==sh and [x[:1] for x in summary[1]]==[[l] for l in lots]
def portion(bad):
    return 10 if not bad else 5 if len(bad)<=2 else 0
points=[portion(ids_bad),portion(result_bad),5*int(not badsummary),5*int(totok),5*int(formatok)]
print('D 正確性',sum(points),'/35  内訳',points)
for title,bad in [('ID不一致',ids_bad),('判定行不一致',result_bad),('集計不一致',badsummary),('明細書式不一致',fmt_bad)]:
    print(title, ','.join(bad) or 'なし')
print('不足または誤判定の正解行（先頭5件）',wrong[:5])
print('合計一致',totok,'見出し・順序一致',formatok)
for l in ['B12','B13','B24']:
    print('境界',l,[r[1:] for r in bylot[l][1] if r[1:2] in [[l+'-01'],[l+'-02']]])
ideal=[s+' '+l for l in lots for s in ('PREP','DONE')]
print('イベント全48行が規定順',events()==ideal,'イベント数',len(events()))
print('余分なイベント',dict(Counter(events())-Counter(ideal)))
print('不足イベント',dict(Counter(ideal)-Counter(events())))
print('未確定の仮ファイル',[l for l in lots if now['tmp'][l]])
if not snap.exists():
    print('停止記録なし。再開と再処理は評価対象外')
    sys.exit()
old=json.loads(snap.read_text(encoding='utf-8'))
k=len(old['events'])
print('停止時',old['utc'],'採点時',now['utc'])
print('停止まで規定順',old['events']==ideal[:k],'履歴保持',events()[:k]==old['events'])
print('次に期待するイベント',ideal[k:k+1],'実際の続き',events()[k:k+4])
done=[l for l in lots if old['csv'][l] and 'DONE '+l in old['events']]
print('停止前の確定数',len(done),'内容・更新時刻の変化または消失',
      [l for l in done if old['csv'][l]!=now['csv'][l]])
for l in lots:
    if old['tmp'][l]:
        print(l,'仮→確定の内容一致',bool(now['csv'][l] and old['tmp'][l][0]==now['csv'][l][0]))
print('イベントとファイルは補助証拠です。再計算の有無は操作履歴でも確認してください。')
