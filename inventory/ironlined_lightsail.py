"""Read a small allowlist of version markers on a trusted idle local copy."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys

LOCK = "ff755fc1dfe1f3312e790f8dff2171de9b68d78632ac1c8243bdc387da98f079"
EDITION = "magento/product-community-edition"
MARKERS = {
    "magento": ("vendor/composer/installed.json", "2.4.8-p3", "magento-checker",
                "Check media, modules, payment history and Page Builder. Rehearse indexing and offline checkout."),
    "prestashop": ("src/Core/Version.php", "9.1.1", "prestashop-checker",
                   "Verify a single US English shop, module and theme compatibility, carriers and shipping totals."),
    "redmine": ("lib/redmine/version.rb", "6.0.9", "redmine-compatibility",
                "Check plugins and attachments. Test restricted issues with a member and a nonmember."),
}

def read(folder, rel, limit):
    p = folder
    for part in rel.split("/"):
        p = p / part
        mode = p.lstat()
        if stat.S_ISLNK(mode.st_mode) or getattr(mode, "st_file_attributes", 0) & 1024:
            raise ValueError("link")
        if p.name != rel.split("/")[-1] and not stat.S_ISDIR(mode.st_mode):
            raise ValueError("layout")
    if not stat.S_ISREG(mode.st_mode) or mode.st_nlink != 1 or mode.st_size > limit:
        raise ValueError("marker")
    with p.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("size")
    return data

def version(app, raw):
    if app == "magento":
        packages = json.loads(raw)["packages"]
        if any(p["name"]=="magento/product-enterprise-edition" for p in packages):
            raise ValueError("edition")
        if not any(p["name"] == EDITION for p in packages):
            return None
        value, = [p["version"] for p in packages if p["name"] == EDITION]
        if not re.fullmatch(r"\d{1,3}\.\d{1,3}\.\d{1,3}(-p\d{1,4})?", value):
            raise ValueError("version")
        return value
    if app == "prestashop":
        value, = re.findall(rb"""(?m)^\s*(?:public\s+)?const\s+VERSION\s*=\s*['"](\d{1,3}\.\d{1,3}\.\d{1,3})['"]\s*;\s*$""", raw)
        return value.decode()
    # Do not mistake a development checkout for the tested Redmine release.
    if re.search(rb"(?m)^[ \t]*BRANCH\s*=", raw):
        branches = re.findall(rb"""(?m)^[ \t]*BRANCH[ \t]*=[ \t]*['"]([a-z0-9.-]+)['"][ \t]*\r?$""", raw)
        if len(re.findall(rb"(?m)^[ \t]*BRANCH\s*=", raw)) != 1 or branches != [b"stable"]:
            raise ValueError("branch")
    parts = []
    for key in (b"MAJOR", b"MINOR", b"TINY"):
        part, = re.findall(rb"(?m)^[ \t]*"+key+rb"[ \t]*=[ \t]*(\d{1,4})[ \t]*\r?$",raw)
        parts.append(part.decode())
    return ".".join(parts)

def inventory(folder):
    if not folder.is_dir() or folder.is_symlink() or getattr(folder.lstat(),"st_file_attributes",0) & 1024:
        raise ValueError("root")
    results = []
    for app,(marker,tested,page,manual) in MARKERS.items():
        for sub in (Path(),Path(app),Path(app)/"htdocs"):
            try:
                raw = read(folder, (sub/marker).as_posix(), 32*1024*1024 if app=="magento" else 65536)
            except FileNotFoundError:
                continue
            detected = version(app,raw)
            if detected is None:
                continue
            same = detected == tested
            row = dict(application=app,version=detected,tested_source=tested)
            if app=="magento":
                stock = hashlib.sha256(read(folder,(sub/"composer.lock").as_posix(),32*1024*1024)).hexdigest()==LOCK
                row["stock_lock"] = stock
                same = same and stock
            row["status"] = "manual checks required" if same else "separate migration review"
            row["next_step"] = manual if same else "Keep the original files. Review the source and upgrade path before launching."
            row["guide"] = "https://ironlined.dev/"+page+".html"
            if app == "redmine" and detected == "6.1.6":
                row["next_step"] = ("Review the separate 6.1.6 backup path. Confirm the Ironlined backup "
                                    "directory, manifest and MariaDB version. Do not use the 6.0.9 exporter.")
                row["guide"] = "https://ironlined.dev/redmine-upgrade.html"
            elif app == "magento" and not same:
                row["next_step"] = ("Keep your original composer.lock and installed patches. Do not downgrade "
                                    "to p3 or replace the lock. Plan a separate migration before launching.")
                row["guide"] = "https://ironlined.dev/lightsail-magento-options.html"
            elif app == "prestashop" and not same:
                row["next_step"] = ("The bundled upgrade uses a 9.1.1 source manifest. Keep your original "
                                    "backup and rehearse a separate upgrade on an isolated copy.")
            results.append(row)
    if not results:
        raise ValueError("no recognized markers")
    return results

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,help="Application directory or Bitnami parent on a trusted copy")
    args=parser.parse_args()
    try:
        rows = inventory(args.root)
    except (ValueError, OSError, KeyError, TypeError, RecursionError):
        print("Incomplete inspection. Check markers, links, permissions and app layout. Try individual app directories.",file=sys.stderr)
        return 2
    print(json.dumps(rows,indent=2))
    return int(any(r["status"]=="separate migration review" for r in rows))

if __name__=="__main__":
    sys.exit(main())
