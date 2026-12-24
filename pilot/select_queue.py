"""Select one approved pilot poster or resume legacy queue automatically. No network."""
import csv,sys,json,os
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
IST=ZoneInfo('Asia/Kolkata')

def select(root, event, schedule, now):
    root=Path(root)
    if list(root.glob('pending_*.txt')):
        raise ValueError('Pending publication requires review; never retry blindly')
    original=int((root/'posting_state.txt').read_text().strip())
    if not 1<=original<=101:raise ValueError('Invalid legacy pointer')
    n=int((root/'pilot/next.txt').read_text().strip())
    if not 101<=n<=113:raise ValueError('Invalid pilot pointer')
    with (root/'pilot/approved.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    if [int(r['id']) for r in rows]!=list(range(101,113)):
        raise ValueError('Exactly twelve approved pilot posts required')
    seen=set(); times=[]
    for r in rows:
        i=int(r['id'])
        if r['image_filename']!=f'pilot/posters/post_{i:03d}.jpg':
            raise ValueError('Unexpected pilot poster path')
        if not r['publish_caption'].strip() or len(r['publish_caption'])>2200:
            raise ValueError('Invalid pilot caption')
        if i<n:
            if r['status']!='Published' or not r['media_id'].isdigit() or r['media_id'] in seen:
                raise ValueError('Pilot history inconsistent; reconcile before proceeding')
            seen.add(r['media_id'])
            dt=datetime.fromisoformat(r['published_at_ist'])
            if dt.tzinfo is None:raise ValueError('Missing time zone')
            times.append(dt.astimezone(IST))
        elif r['status']!='Approved' or r['media_id'] or r['published_at_ist']:
            raise ValueError('Unapproved or inconsistent pilot row')
    if n==113:
        if original==101:return dict(mode='skip',reason='All original and pilot posts complete')
        return dict(mode='legacy',number=original,state='posting_state.txt',csv='instagram_master.csv',image=f'posters/post_{original:03d}.jpg')
    if event!='schedule' or schedule not in ('30 1 * * *','30 14 * * *'):
        return dict(mode='skip',reason='Pilot posts only at scheduled 7 AM / 8 PM IST. Legacy paused.')
    now=now.astimezone(IST)
    if sum(t.date()==now.date() for t in times)>=2:
        return dict(mode='skip',reason='Pilot daily limit reached; no catch-up')
    if times and now-max(times)<timedelta(hours=4):
        return dict(mode='skip',reason='Pilot spacing guard; no catch-up')
    return dict(mode='pilot',number=n,state='pilot/next.txt',csv='pilot/approved.csv',image=f'pilot/posters/post_{n:03d}.jpg')

if __name__=='__main__':
    path=os.environ.get('GITHUB_EVENT_PATH')
    event=json.loads(Path(path).read_text()) if path else {}
    print(json.dumps(select(Path.cwd(),os.environ.get('GITHUB_EVENT_NAME',''),event.get('schedule',''),datetime.now(IST))))
