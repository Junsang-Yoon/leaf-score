"""라벨러가 돌려준 *_done.zip 을 풀고 진행 상태를 출력한다. Windows Compress-Archive 로 만든 zip 은 안 경로가 `labels\\파일명` (백슬래시)라 `unzip` 이 못 푼다 → `\\` 를 `/` 로 정규화하고 `..`·절대 경로는 거부한다. zip 파일과 안의 파일 이름은 바꾸지 않는다.
사용: .venv/bin/python pipeline1204/unzip_done.py <zip> <풀 폴더> [<zip> <풀 폴더> ...]"""
import sys, zipfile, csv, json, collections
from pathlib import Path

def extract(zp, dest):
    dest = Path(dest); dest.mkdir(parents=True, exist_ok=True); n = 0; bs = 0
    with zipfile.ZipFile(zp) as z:
        for info in z.infolist():
            raw = info.filename; name = raw.replace("\\", "/"); bs += raw != name
            if name.endswith("/"): continue
            p = Path(name); assert ".." not in p.parts and not name.startswith("/"), f"위험한 경로 거부: {raw}"
            out = dest / name; out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(z.read(info)); n += 1
    return n, bs

def status(d):
    d = Path(d); rv = list(csv.DictReader(open(d / "reviewed.csv"))); pk = list(csv.DictReader(open(d / "pack.csv"))); meta = json.load(open(d / "pack.json"))
    c = collections.Counter(r["status"] for r in rv); lab = [p for p in (d / "labels").glob("*.txt") if p.read_text().split()]
    return f"{d.name}: 묶음 이름 {meta['labeler']}, 확인 {len(rv)}/{len(pk)}장, ok {c['ok']} / edited {c['edited']} / none {c['none']}, 박스 있는 라벨 파일 {len(lab)}"

if __name__ == "__main__":
    a = sys.argv[1:]
    for zp, dest in zip(a[::2], a[1::2]):
        n, bs = extract(zp, dest); print(f"{zp} → {dest}: {n}개 파일 (백슬래시 경로 {bs}개 정규화)"); print("  " + status(dest))
