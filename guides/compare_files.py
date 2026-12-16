"""Compare regular files on two trusted idle local copies without printing paths."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import os
import stat
import sys


def inventory(folder):
    root = Path(folder)
    items = {}
    pending = [root]
    while pending:
        p = pending.pop()
        info = p.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            raise ValueError("link")
        if stat.S_ISDIR(info.st_mode):
            if p != root and p.is_mount():
                raise ValueError("nested mount")
            pending.extend(p.iterdir())
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and p != root:
            with p.open("rb") as f:
                items[p.relative_to(root).as_posix()] = file_digest(f, "sha256").digest()
        else:
            raise ValueError("unexpected file")
    return items


def compare(source, restored):
    a, b = source.resolve(strict=True), restored.resolve(strict=True)
    if os.path.samefile(a, b) or a in b.parents or b in a.parents:
        raise ValueError("copies overlap")
    old, new = inventory(source), inventory(restored)
    if not old or not new:
        raise ValueError("empty copy")
    return dict(source=len(old), restored=len(new), missing=len(old.keys() - new.keys()),
                extra=len(new.keys() - old.keys()),
                changed=sum(old[k] != new[k] for k in old.keys() & new.keys()))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("restored", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.source, args.restored)
    except (OSError, ValueError, RuntimeError):
        print("Incomplete check. Use separate, nonempty, readable local copies without links or mounts.",
              file=sys.stderr)
        return 2
    print(" ".join(f"{key}={value}" for key, value in result.items()))
    return int(any(result[key] for key in ("missing", "extra", "changed")))


if __name__ == "__main__":
    sys.exit(main())
