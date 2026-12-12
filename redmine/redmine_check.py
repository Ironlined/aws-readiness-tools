#!/usr/bin/env python3
"""Screen a stock Bitnami Lightsail Redmine source for Ironlined Redmine 7.0.4.
No AWS access, Rails execution, configuration parsing or database login.
"""
import argparse
import json
import os
import re
import stat
import sys

from pathlib import Path

GUIDE = 'https://ironlined.dev/redmine-migration.html'
RULES = {
    'runtime': ('Can the source run the export tools before you pause writes?',
                'On the source, check Python 3.11+ with hashlib.file_digest, Ruby, Bundler, mariadb, mariadb-dump and gzip. Run the downloaded checker with --root /opt/bitnami/redmine on the source itself.',
                'Keep the source running. Resolve missing tools in a rehearsal before scheduling downtime.'),
    'capacity': ('Do you have a tested rollback and enough protected space?',
                 'Verify a snapshot, permissions, space for the dump and attachments, and a plan to restart writers. Check free space on the actual export volume.',
                 'Rehearse recovery and provide dedicated protected export storage before pausing writes.'),
    'source': ('Is this stock Bitnami Lightsail Redmine 6.0.9?',
               'Check Administration > Information and the original Lightsail blueprint.',
               'Confirm the source with support. A separate 6.1.6 backup test does not qualify a 6.1.6 Lightsail export.'),
    'database': ('Does the production database match the stock local layout?',
                 'In config/database.yml check production locally. Expect mysql2, database bitnami_redmine, and host localhost, 127.0.0.1 or unset. Do not share the file.',
                 'The stock exporter requires that local database configuration. Plan a separate database move.'),
    'plugins': ('Is Redmine running without plugins?',
                'Check Administration > Plugins. Review custom themes separately.',
                'The exporter rejects loaded plugins. Plan how to preserve plugin data before changing anything.'),
    'login': ('Are all logins local to Redmine?',
              'Check LDAP authentication and other external authentication sources, including unused entries.',
              'The exporter rejects configured external authentication sources. Plan account access and test local administrator recovery.'),
    'repos': ('Are all projects free of repository integrations?',
              'Review each project’s repository settings, including archived projects.',
              'Configured repositories require a separate migration. Preserve repository history and access settings.'),
    'key': ('Is the Redmine database cipher key unset?',
            'Check the effective database_cipher_key setting privately. This is separate from disk encryption.',
            'Plan a separate key migration. Do not delete or share your key.'),
    'storage': ('Does Redmine use its standard local files directory?',
                'Check the effective attachments_storage_path. It must resolve to the Redmine files directory.',
                'Custom attachment storage needs a separate transfer and validation plan.'),
    'files': ('Are all referenced attachments present and stored as ordinary files?',
              'Check for missing attachments, symbolic links, hard-linked files and special files. Choose Unsure if you only sampled downloads.',
              'Repair missing attachments or unsupported file types on a copy and recheck. The export must preserve attachment contents.'),
    'schema': ('Does the database contain only base tables, without triggers, routines or events?',
               'Ask your database administrator to check the bitnami_redmine schema, including views. Use Unsure if visibility is limited.',
               'The exporter excludes custom database objects. Inventory and migrate them separately.'),
}
REVIEW = {'source','capacity'}
def prerequisites():
    import shutil, hashlib
    search='/opt/bitnami/ruby/bin:/opt/bitnami/mariadb/bin:/usr/local/bin:/usr/bin:/bin'
    missing=[name for name in ('ruby','bundle','mariadb','mariadb-dump','gzip','pgrep','bash','mktemp','cp','mv') if not shutil.which(name,path=search)]
    if sys.version_info < (3,11) or not callable(getattr(hashlib,'file_digest',None)):
        missing.append('Python 3.11+ with hashlib.file_digest')
    if Path(sys.executable).resolve()!=Path('/usr/bin/python3').resolve():
        missing.append('confirm the exporter uses this same python3 interpreter')
    return missing

def inspect_layout(root):
    """Read only version constants and directory metadata. Never load app code."""
    result = {}
    try:
        with (root/'lib/redmine/version.rb').open('rb') as stream:
            raw = stream.read(16385)
        values = []
        for key in ('MAJOR', 'MINOR', 'TINY'):
            matches = re.findall(rb'(?m)^[ \t]*'+key.encode()+rb'[ \t]*=[ \t]*(\d{1,4})[ \t]*\r?$', raw)
            if len(matches) != 1:
                break
            values.append(int(matches[0]))
        if len(values) == 3 and len(raw) <= 16384:
            result['version'] = '.'.join(map(str,values))
            if values != [6,0,9]:
                result['source'] = 'no'
    except OSError:
        pass
    try:
        if any(p.is_dir() and (p/'init.rb').is_file() for p in (root/'plugins').iterdir()):
            result['plugin_review'] = True
    except OSError:
        pass
    if not (root/'files').is_dir():
        result['storage_review'] = True
    return result

def inspect_files(root):
    """Check metadata only. Follow no links within files and report no paths."""
    counts = dict(ordinary=0, unsupported=0, unreadable=0)
    folder = root/'files'
    # Bitnami stores attachments on a separate persistent path.
    if root == Path('/opt/bitnami/redmine') and folder.is_symlink():
        allowed = Path('/bitnami/redmine/files')
        try:
            if os.readlink(folder) == str(allowed) and allowed.resolve(strict=True) == allowed:
                folder = allowed
        except (OSError,RuntimeError):
            pass
    pending = [folder]
    while pending:
        folder = pending.pop()
        try:
            if not stat.S_ISDIR(folder.lstat().st_mode):
                counts['unreadable'] += 1
                continue
            with os.scandir(folder) as directory:
                for entry in directory:
                    try:
                        info = os.stat(entry.path, follow_symlinks=False)
                    except OSError:
                        counts['unreadable'] += 1
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        pending.append(Path(entry.path))
                    elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                        counts['ordinary'] += 1
                    else:
                        counts['unsupported'] += 1
        except OSError:
            counts['unreadable'] += 1
    return counts

def assess(answers, observed=None):
    observed = observed or {}
    if not isinstance(answers,dict) or set(answers)-set(RULES) or any(
            v not in ('yes','no','unsure') for v in answers.values()):
        raise ValueError('Use the listed check IDs and yes, no or unsure.')
    answers = dict(answers)
    if observed.get('missing'):
        answers['runtime']='no'
    if observed.get('local') and not observed.get('version') and answers.get('source')!='no':
        answers['source']='unsure'
    scan = observed.get('scan')
    if scan and scan['unsupported']:
        answers['files'] = 'no'
    elif scan and scan['unreadable'] and answers.get('files') != 'no':
        answers['files'] = 'unsure'
    if observed.get('source') == 'no':
        answers['source'] = 'no'
    findings = []
    for key,(_,hint,action) in RULES.items():
        answer = answers.get(key,'unsure')
        if answer == 'no':
            if key=='runtime' and observed.get('missing'):
                action+=' Check '+', '.join(observed['missing'])+'.'
            findings.append((key,'review' if key in REVIEW else 'blocked',action))
        elif key == 'plugins' and observed.get('plugin_review'):
            findings.append((key,'review','Plugin files detected. Confirm the loaded plugin list on an isolated copy.'))
        elif key == 'storage' and observed.get('storage_review'):
            findings.append((key,'review','The files directory was missing or inaccessible. Check the installation path and permissions.'))
        elif answer == 'unsure':
            findings.append((key,'review',hint))
    status = ('blocked' if any(f[1]=='blocked' for f in findings) else
              'review' if findings else 'rehearse')
    return dict(status=status, findings=[dict(check=k,status=s,action=a) for k,s,a in findings],
                detected_version=observed.get('version'),file_scan=scan,guide=GUIDE)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,help='Optional trusted local Redmine directory for version and layout hints')
    parser.add_argument('--scan-files',action='store_true',help='Walk local attachment metadata under --root/files without reading contents')
    parser.add_argument('--answers',type=Path,help='Noninteractive JSON object. Missing answers require review.')
    parser.add_argument('--json',action='store_true',help='Print a structured result')
    parser.add_argument('--questions',action='store_true',help='Print check IDs and guidance, then exit')
    args=parser.parse_args()
    if args.questions:
        print(json.dumps({k:dict(question=v[0],hint=v[1]) for k,v in RULES.items()},indent=2))
        return 0
    if args.scan_files and not args.root:
        parser.error('--scan-files requires --root.')
    if args.root and not args.root.is_dir():
        parser.error('Expected a readable Redmine installation directory.')
    observed=inspect_layout(args.root) if args.root else {}
    if args.root:
        observed['local']=True
        if args.root.absolute()==Path('/opt/bitnami/redmine'):
            observed['missing']=prerequisites()
    if args.scan_files:
        observed['scan']=inspect_files(args.root)
    if args.answers:
        try:
            answers=json.loads(args.answers.read_text(encoding='utf-8-sig'))
        except (ValueError,OSError,RecursionError):
            parser.error('Cannot read the answers JSON. Do not supply a configuration file.')
    else:
        if not sys.stdin.isatty():
            parser.error('Interactive terminal or --answers required.')
        print('Answer yes, no or unsure. Never enter credentials or configuration values.',file=sys.stderr)
        if args.root:
            print('Detected version:',observed.get('version','unknown'),file=sys.stderr)
        answers={}
        for k,(question,hint,_) in RULES.items():
            print(question,hint,file=sys.stderr)
            while True:
                print('[y/n/unsure] ',end='',file=sys.stderr,flush=True)
                line=sys.stdin.readline()
                if not line:
                    parser.error('Incomplete interview.')
                val=line.strip().lower()
                if val in ('y','yes','n','no','u','unsure',''):
                    answers[k]={'y':'yes','n':'no','u':'unsure','':'unsure'}.get(val,val)
                    break
    try:
        report=assess(answers,observed)
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report,indent=2))
    else:
        if report['file_scan']:
            print('File metadata:',report['file_scan'])
        print({'rehearse':'Ready for a private rehearsal. This is not a migration guarantee.',
               'blocked':'Stock export blocked. Keep the source intact.',
               'review':'Review before subscribing.'}[report['status']])
        for item in report['findings']:
            print(item['check'],item['status'],item['action'],sep=' | ')
        print(GUIDE)
    return {'rehearse':0,'review':1,'blocked':3}[report['status']]

if __name__=='__main__':
    sys.exit(main())


