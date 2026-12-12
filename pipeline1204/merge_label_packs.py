"""[4b] 라벨러가 돌려준 묶음 폴더들을 합친다: primary 라벨 → labels_all (초안은 labels_draft 에 백업), second 라벨 → 일치도 계산.
- 사람이 확인하지 않은 이미지(reviewed.csv 에 없음)는 합치지 않고 초안 그대로 두며 개수를 알린다 (학습 전에 0 이어야 함).
- 일치도: tools/label_agreement.py (라벨 유무 κ, 점 거리 중앙값·90%·16px 이내 비율, 부위 κ). 결과: outputs/<NAME>/label_agreement/<데이터셋 이름>/
- 기록: <데이터셋>/reviewed.csv (image,status,labeler)
사용: .venv/bin/python pipeline1204/merge_label_packs.py <config yaml> <돌려받은 묶음 폴더 ...> [--map-prefix data/processed/day1204/maps/p03_leafA_train/pi_empty01]"""
import argparse, shutil, subprocess, sys
from common import *
import json
from fingertip.common import load_cfg, data_dir


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config"); ap.add_argument("packs", nargs="+"); ap.add_argument("--map-prefix", default=None)
    ap.add_argument("--actual", nargs="*", default=[], metavar="묶음이름=실제사람", help="묶음 이름과 실제 라벨러가 다를 때 (예: packB=labelerB packC=labelerA). 두 묶음의 실제 라벨러가 같은 이중 라벨 쌍은 '사람 간 일치도'에서 빼고 '같은 사람 재현성'으로 따로 계산한다")
    a = ap.parse_args(); cfg = load_cfg(a.config); D = data_dir(cfg); P = D / "label_packs"
    asg = {r["image"]: r for r in csv.DictReader(open(P / "assignment.csv"))}
    packs = {}
    for p in a.packs:
        p = Path(p); meta = json.load(open(p / "pack.json")); packs[meta["labeler"]] = p
    if not (D / "labels_draft").exists(): shutil.copytree(D / "labels_all", D / "labels_draft")
    actual = dict(x.split("=", 1) for x in a.actual)
    def grp(p1, p2):
        if not actual: return "all"
        return "same_person" if actual.get(p1, p1) == actual.get(p2, p2) else "between_persons"
    SEC = P / "second_labels"; PRI = P / "primary_for_double"; [shutil.rmtree(x) for x in (SEC, PRI) if x.exists()]; SEC.mkdir(); PRI.mkdir()
    rev_all = {}; merged = 0; unrev = 0; missing = 0
    for img, r in asg.items():
        stem = Path(img).stem; pl = r["primary"]
        if pl not in packs: missing += 1; continue
        rv = {x["image"]: x["status"] for x in csv.DictReader(open(packs[pl] / "reviewed.csv"))} if (packs[pl] / "reviewed.csv").exists() else {}
        if img not in rv: unrev += 1; continue
        src = packs[pl] / "labels" / (stem + ".txt")
        (D / "labels_all" / (stem + ".txt")).write_text(src.read_text() if src.exists() else ""); rev_all[img] = (rv[img], pl); merged += 1
        if r["second"] and r["second"] in packs:
            rv2 = {x["image"]: x["status"] for x in csv.DictReader(open(packs[r["second"]] / "reviewed.csv"))} if (packs[r["second"]] / "reviewed.csv").exists() else {}
            s2 = packs[r["second"]] / "labels" / (stem + ".txt")
            if img in rv2:
                g = grp(pl, r["second"]); (SEC / g).mkdir(exist_ok=True); (PRI / g).mkdir(exist_ok=True)
                (SEC / g / (stem + ".txt")).write_text(s2.read_text() if s2.exists() else ""); (PRI / g / (stem + ".txt")).write_text(src.read_text() if src.exists() else "")
    with open(D / "reviewed.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["image", "status", "labeler"]); [w.writerow([k, *v]) for k, v in rev_all.items()]
    print(f"합침 {merged}장 | 사람이 확인 안 한 primary {unrev}장(초안 유지) | 묶음이 안 온 라벨러 몫 {missing}장")
    groups = sorted(d.name for d in SEC.iterdir() if d.is_dir())
    if not groups: print("이중 라벨 쌍이 아직 없음 (두 사람이 모두 끝낸 이미지 0장)")
    for g in groups:
        n2 = len(list((SEC / g).glob("*.txt")))
        label = {"all": "전체 이중 라벨 쌍", "between_persons": "사람 간 일치도 (서로 다른 사람)", "same_person": "같은 사람 재현성 (실제 라벨러가 같은 두 묶음)"}[g]
        print(f"\n### {label}: {n2}쌍")
        cmd = [sys.executable, str(ROOT / "tools/label_agreement.py"), "--a", str(PRI / g), "--b", str(SEC / g), "--out", str(RES / "label_agreement" / cfg["name"] / g), "--size", "1280x720"] + (["--map-prefix", a.map_prefix] if a.map_prefix else [])
        print(subprocess.run(cmd, capture_output=True, text=True).stdout)

if __name__ == "__main__":
    import json
    main()
