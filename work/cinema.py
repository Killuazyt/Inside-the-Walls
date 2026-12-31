"""Native camera and timing table, no resampling of scene time."""
from pathlib import Path
from itertools import groupby
import json,sys
from reels import SLATE
import argparse
ROOT=Path(__file__).resolve().parent
OUT=ROOT.parent/'outputs'
SOURCES=['00_Atlas','01_Shiganshina','02_Trost','03_Stohess','04_Mitras']
# A moving survey with cuts on bread, fire, the boats, water jets, and circular openings.
EDIT=[
    (1,4,48),(1,1,54),(1,12,36),(1,16,36),(1,20,48),(1,23,36),
    (2,14,36),(2,1,48),
    (3,1,48),(3,17,36),
    (4,7,38),(4,19,32),(4,21,38),(4,24,42),(4,37,48)]
def frames(edit=EDIT):
    index=0
    for n,(i,shot,length) in enumerate(edit,1):
        code=SOURCES[i]
        cam=json.loads((ROOT/'reports'/(code+'.json')).read_text())['timeline'][shot-1]
        assert shot==cam['number']
        start=(120-length)//2
        end=start+length-1
        yield dict(index=n,d=i,code=code,shot=shot,name=cam['name'].strip(),length=length,offset=index,t=index/24,
                   start=start,end=end,frame=cam['frame']+start,last=cam['frame']+end)
        index+=length

def schedule(sample=12,width=1280,folder='motion',clip=None):
    result=[]
    for num,sub in groupby(frames(),key=lambda t:t['code']):
        if clip is not None and int(num[:2]) not in clip: continue
        throws=','.join(f"{s['shot']}@{s['start']}-{s['end']}" for s in sub)
        ops=f'{throws} --width {width} --samples {sample} --tile 1536 --folder {folder} --fixed-seed'
        result.append(['film',f'outputs/{num}.blend',ops])
    return result
def folder(t,folder='motion'):
    return ROOT/folder/t['code']/('%02d'%t['shot'])
def file(t,i,where='motion'):
    return folder(t,where)/('%04d.png'%i)
def validate(path):
    if not path.is_file() or path.stat().st_size<60000:return False
    with path.open('rb') as f:
        f.seek(-8,2)
        return f.read(4)==b'IEND'
def status():
    from datetime import datetime,timezone
    q=list(frames())
    paths=[file(t,i) for t in q for i in range(t['start'],t['end']+1)]
    avail=[p for p in paths if validate(p)]
    found=set(avail)
    misses=[p for p in paths if p not in found]
    print(len(avail),'/',len(paths),'frames,',round(len(avail)/24,2),'s /',len(paths)/24)
    if not avail:return
    times=sorted(p.stat().st_mtime for p in avail)
    tail=times[-101:]
    secs=(tail[-1]-tail[0])/max(1,len(tail)-1)
    print('Recent',round(secs,2),'s/frame; projected',datetime.fromtimestamp(times[-1]+len(misses)*secs,timezone.utc))
    if misses: print('First remaining',misses[0].relative_to(ROOT))
if __name__=='__main__':
    if 'commands' in sys.argv:print(json.dumps(schedule()))
    elif 'status' in sys.argv:status()
    else:
        print(sum(t['length'] for t in frames())/24)
        for t in frames():print(t['index'],t['d'],t['shot'],t['t'],t['length']/24,t['name'],t['frame'],t['last'])
