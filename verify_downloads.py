"""Verify public Ironlined downloads against this checkout without extracting archives."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

ARCHIVES = {
    "ironlined-readiness.zip": ("checks", "README.md backup_check.py store_check.py test_backup.py test_store.py"),
    "ironlined-redmine-checker.zip": ("redmine", "README.md redmine_check.py answers.json checks.sql test_checker.py"),
}
EXPECTED = {
    "ironlined-readiness.zip": "8f8f047a77766d6a58b95179ea9e7c4de7247c2f89c8d1b75ceb8519278ff204",
    "ironlined-redmine-checker.zip": "5a40304df7c223a6486223435e7f9028c7d93d7ea601299829553ea68834e40e",
}

def fetch(name):
    url = "https://ironlined.dev/" + name
    with urlopen(Request(url, headers={"User-Agent":"Ironlined-Check/1.0"}), timeout=20) as response:
        raw = response.read(1048577)
        if response.geturl() != url or len(raw) > 1048576:
            raise ValueError(name)
        return raw

def verify(raw, folder, names):
    with ZipFile(BytesIO(raw)) as archive:
        if sorted(archive.namelist()) != sorted(names.split()) or archive.comment:
            raise ValueError("Unexpected archive contents")
        for info in archive.infolist():
            original = (Path(folder) / info.filename).read_bytes()
            if info.file_size != len(original) or archive.read(info) != original:
                raise ValueError(info.filename)

def main():
    sums = []
    for name, (folder, names) in ARCHIVES.items():
        raw = fetch(name)
        if sha256(raw).hexdigest() != EXPECTED[name]:
            raise ValueError("Review changed download before release")
        verify(raw, folder, names)
        Path(name).write_bytes(raw)
        sums.append(f"{sha256(raw).hexdigest()}  {name}\n")
    for script in ("readiness.js", "allowlist.js"):
        if fetch(script) != (Path("web") / script).read_bytes():
            raise ValueError(script)
    Path("SHA256SUMS").write_text("".join(sums), encoding="ascii", newline="\n")

if __name__ == "__main__":
    main()
