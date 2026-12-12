#!/usr/bin/env python3
"""Inspect a trusted, idle local copy. No database access or application execution."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

LOCK='ff755fc1dfe1f3312e790f8dff2171de9b68d78632ac1c8243bdc387da98f079'

def child(root, name, directory=False):
    p=root
    for part in Path(name).parts:
        p=p/part
        info=p.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ValueError('Link in application path')
        if p.name!=Path(name).name and not stat.S_ISDIR(info.st_mode):
            raise ValueError('Unexpected directory')
    if not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode):
        raise ValueError('Unexpected file type')
    if info.st_dev != root.stat().st_dev:
        raise ValueError('Separate filesystem needs review')
    return p

def inventory(folder):
    todo=[folder]
    device=folder.stat().st_dev
    summary=dict(files=0,bytes=0,review_entries=0,unreadable=0)
    while todo:
        try:
            with os.scandir(todo.pop()) as entries:
                for entry in entries:
                    try:
                        s=Path(entry.path).lstat()
                        if s.st_dev!=device or entry.is_symlink():
                            summary['review_entries']+=1
                        elif stat.S_ISDIR(s.st_mode):
                            todo.append(Path(entry.path))
                        elif stat.S_ISREG(s.st_mode) and s.st_nlink==1:
                            summary['files']+=1
                            summary['bytes']+=s.st_size
                        else:
                            summary['review_entries']+=1
                    except OSError:
                        summary['unreadable']+=1
        except OSError:
            summary['unreadable']+=1
    return summary

def inspect(product,root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Use an application directory')
    issues=[]
    counts={}
    if product=='magento':
        lock=child(root,'composer.lock')
        with lock.open('rb') as src:
            h=hashlib.sha256()
            for block in iter(lambda:src.read(131072),b''):
                h.update(block)
        if h.hexdigest()!=LOCK:
            issues.append('The lock differs from the tested Bitnami 2.4.8-p3 source. Do not replace it to force a match.')
        deps=child(root,'vendor/composer/installed.json')
        if deps.stat().st_size>32*1024**2:
            raise ValueError('Unexpected package inventory size')
        packages=json.loads(deps.read_bytes())['packages']
        if [p['version'] for p in packages if p['name']=='magento/product-community-edition']!=['2.4.8-p3']:
            issues.append('Check the Magento Open Source version. The tested source is 2.4.8-p3.')
        media=child(root,'pub/media',True)
        manual='Check database prefixes, local storage, custom code, Braintree orders and tokens, and Page Builder image settings separately.'
    else:
        media=child(root,'img',True)
        for directory in ['modules','themes']:
            with os.scandir(child(root,directory,True)) as entries:
                for entry in entries:
                    if entry.is_symlink():
                        issues.append('Review a link under '+directory+'.')
                    elif entry.is_dir(follow_symlinks=False):
                        counts[directory]=counts.get(directory,0)+1
        manual='Confirm 9.1.1, one US English shop, module and theme support, and shipping requirements in the back office. Directory counts do not establish enabled modules.'
    stats=inventory(media)
    if stats['review_entries'] or stats['unreadable'] or not stats['files']:
        issues.append('Review missing, unreadable, linked, special or separately mounted media before export.')
    return dict(product=product,media=stats,directory_counts=counts,issues=issues,manual_checks=manual,
                status='review required' if issues else 'file checks complete, manual checks required')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('product',choices=['magento','prestashop'])
    parser.add_argument('root',type=Path)
    args=parser.parse_args()
    try:
        result=inspect(args.product,args.root)
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        print('Incomplete inspection. Check the local path, stock layout and read permissions.',file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2))
    return 1 if result['issues'] else 0
if __name__=='__main__':
    sys.exit(main())
