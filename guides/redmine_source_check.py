"""Compare Redmine Ruby migration and model files to upstream releases, offline."""
from pathlib import Path
import argparse
import hashlib
import json
import stat
import sys

# SHA-256 of sorted relative paths and file hashes. See lightsail-recovery.md.
REFERENCES = {
    "6.0.9": {
        "db/migrate": "7e4f5072892a3879accab18d4d2d812d90a33acd0383503179d2456b823e9720",
        "app/models": "218f1b3c2cf875c5e177ba5bffa14a18a361f252d2830d9b04adb89653370d97"
    },
    "6.0.13": {
        "db/migrate": "7e4f5072892a3879accab18d4d2d812d90a33acd0383503179d2456b823e9720",
        "app/models": "e204a9dceb44be79fa6ad375f7197ef7128769d6da8bbdca0e4f91f3b402164c"
    },
    "6.1.7": {
        "db/migrate": "d4e27165b317907bb4e815de332294bfd76200714febd7ceae9377f7917517d0",
        "app/models": "0c0f7803a4f42906a43a8351a4d8b3568fe1dd8846b644649dfed7b2a4c2b1c9"
    }
}

def regular(path, mode):
    info = path.lstat()
    if (not mode(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 1024
            or (mode == stat.S_ISREG and info.st_nlink != 1)):
        raise ValueError('unsupported entry')
    return info


def fingerprint(root, group):
    folder = root
    for part in group.split('/'):
        folder = folder / part
        regular(folder, stat.S_ISDIR)
    rows = []
    pending = [folder]
    seen = 0
    while pending:
        for path in pending.pop().iterdir():
            seen += 1
            if seen > 5000:
                raise ValueError('too many entries')
            if stat.S_ISDIR(path.lstat().st_mode):
                regular(path, stat.S_ISDIR)
                pending.append(path)
                continue
            info = regular(path, stat.S_ISREG)
            if path.suffix != '.rb':
                continue
            if info.st_size > 4 * 1024 * 1024:
                raise ValueError('oversize')
            with path.open('rb') as file:
                rows.append([path.relative_to(root).as_posix(), hashlib.file_digest(file, 'sha256').hexdigest()])
    if not rows:
        raise ValueError('empty')
    return hashlib.sha256(json.dumps(sorted(rows), separators=(',', ':')).encode()).hexdigest()


def check(root, release):
    regular(root, stat.S_ISDIR)
    return {key: fingerprint(root, key) == value for key, value in REFERENCES[release].items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='Trusted, idle copy of the Redmine application')
    parser.add_argument('version', choices=sorted(REFERENCES))
    args = parser.parse_args()
    try:
        result = check(args.root, args.version)
    except (OSError, ValueError):
        print('Could not verify the copy. Check access, folder layout, links and sizes locally.', file=sys.stderr)
        return 2
    for group, matched in result.items():
        print(group, 'matches' if matched else 'differs')
    print('File comparison only. Database, plugins, attachments and import support remain separate checks.')
    return 0 if all(result.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
