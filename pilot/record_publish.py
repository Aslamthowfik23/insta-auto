"""Mark one confirmed media publication; preserve original CSV schema in legacy mode."""
import csv,sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
def record(path,number,media_id,mode):
    path=Path(path)
    if not media_id.isdigit():raise ValueError('Invalid media ID')
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f); fields=reader.fieldnames; rows=list(reader)
    matches=[r for r in rows if int(r['id'])==int(number)]
    if len(matches)!=1 or 'status' not in fields:raise ValueError('Cannot update CSV publication status')
    r=matches[0]
    if mode=='pilot':
        if path.name!='approved.csv' or r['status']!='Approved' or r['media_id'] or any(x['media_id']==media_id for x in rows):
            raise ValueError('Pilot row already used or not approved')
        r['published_at_ist']=datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(timespec='seconds')
        r['media_id']=media_id
    elif mode!='legacy':raise ValueError('Invalid mode')
    r['status']='Published'
    temp=path.with_suffix('.tmp')
    with temp.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    temp.replace(path)
if __name__=='__main__':record(*sys.argv[1:])
