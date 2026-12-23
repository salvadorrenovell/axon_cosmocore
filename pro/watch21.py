"""Passive local watcher for the AXON Planck queue, no job submission."""
import json,time,sys
from pathlib import Path
from control20 import status
from audit_planck20 import audit

def classify(active,state,steps,age):
    if state=='error':return 'error'
    if not active:
        if state=='finished' and all(v==5000 for v in steps.values()) and len(steps)==4:
            return 'verify'
        return 'paused' if state=='paused' else 'stopped'
    if state=='checking':return 'checking'
    return 'stalled' if age>=900 else 'running'

def watch(root):
    last=None
    changed=time.monotonic()
    previous=None
    while True:
        try:
            q=json.loads((root/'queue.json').read_bytes())
            snap=status(root)
            if snap['steps']!=last:
                changed=time.monotonic()
                last=snap['steps']
            phase=classify(snap['queue_active'],q['status'],last,time.monotonic()-changed)
            if phase=='verify':
                report=audit(root)
                phase=report['outcome']
            record=dict(timestamp=time.time(),phase=phase,**snap)
        except Exception as exc:
            record=dict(timestamp=time.time(),phase='read_error',error=str(exc))
        temp=root/'monitor.tmp'
        temp.write_text(json.dumps(record))
        temp.replace(root/'monitor.json')
        key=(record['phase'],record.get('steps'))
        if key!=previous:
            with (root/'monitor.jsonl').open('a') as log:
                print(json.dumps(record),file=log)
            print(record,flush=True)
            previous=key
        if record['phase'] in ('within_limits','outside_limits','stopped','error','paused'):
            break
        time.sleep(20)

if __name__=='__main__':
    watch(Path(sys.argv[1]))
