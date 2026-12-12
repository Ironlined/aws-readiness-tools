#!/usr/bin/env python3
"""Read a local Ironlined Metabase backup status receipt. Never reads a key or archive."""
import argparse, json, math, stat, time
from pathlib import Path

def review(data, target, now):
    if not isinstance(data,dict) or not math.isfinite(target) or target<=0:
        raise ValueError()
    last=data.get('last_success_at')
    issues=[]
    if data.get('outcome')!='success' or data.get('phase')!='complete':
        issues.append('Latest attempt incomplete or failed. Check the backup service before pruning.')
    if type(last) is not int or not 0<last<=now:
        issues.append('No valid success time. Check the host clock and upload history.')
    elif now-last>target*3600:
        issues.append('Last successful upload exceeds the selected age limit.')
    remote=data.get('remote')
    if not isinstance(remote,dict) or not isinstance(remote.get('version_id'),str) or remote['version_id'].strip() in ('','null'):
        issues.append('No usable remote version ID recorded.')
    return issues

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('receipt',type=Path)
    p.add_argument('--max-hours',type=float,required=True)
    args=p.parse_args()
    try:
        info=args.receipt.lstat()
        if info.st_size>1048576 or not stat.S_ISREG(info.st_mode): raise ValueError()
        checks=review(json.loads(args.receipt.read_bytes()),args.max_hours,time.time())
    except (OSError,ValueError,RecursionError):
        p.error('Use a small local status JSON file and a positive age limit.')
    print('\n'.join(checks) or 'Receipt is recent and reports a completed upload.')
    print('Verify that the S3 version still exists. Test a restore separately with the matching key.')
    return int(bool(checks))
if __name__=='__main__':
    raise SystemExit(main())
