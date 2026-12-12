"""[4] 라벨링 묶음 분할: 2–3명이 나눠 고칠 수 있게 클립 단위로 이미지를 나누고, 전체의 10% 는 두 사람이 따로 라벨링(이중 라벨).
- 클립 단위 분할: 같은 클립의 연속 프레임은 한 사람이 맡는다 (이미지 수가 비슷해지도록 큰 클립부터 가장 적게 맡은 사람에게).
- 이중 라벨: 무작위(seed 고정) 10% 이미지를 원래 담당(primary)과 다른 사람(second)에게도 준다. 합칠 때는 primary 라벨을 쓰고 second 는 일치도 계산용.
- 묶음 폴더: data/processed/fingertip/<데이터셋>/label_packs/<라벨러>/ (images/, labels/ 초안 복사, pack.csv, pack.json) + 같은 이름의 .zip. 외부 업로드 없이 AirDrop·USB 등으로 전달.
사용: .venv/bin/python pipeline1204/make_label_packs.py <config yaml> --labelers labelerA labelerB labelerC [--double-frac 0.10] [--seed 0]
라벨러 이름은 폴더 이름이므로 영문/숫자 권장 (한글도 동작)."""
import argparse, json, random, shutil
from common import *
from fingertip.common import load_cfg, data_dir, read_manifest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config"); ap.add_argument("--labelers", nargs="+", required=True); ap.add_argument("--double-frac", type=float, default=0.10); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(); cfg = load_cfg(a.config); D = data_dir(cfg); rows = read_manifest(cfg); L = a.labelers
    KIND = "TEST" if cfg.get("all_test") else "TRAIN"
    assert len(L) >= 2, "이중 라벨에는 라벨러가 2명 이상 필요"
    P = D / "label_packs"
    if P.exists(): shutil.rmtree(P)
    clips = {}
    for r in rows: clips.setdefault(r["clip"], []).append(r)
    load = {l: 0 for l in L}; primary = {}
    for c, rs in sorted(clips.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        l = min(L, key=lambda x: (load[x], L.index(x))); load[l] += len(rs)
        for r in rs: primary[r["image"]] = l
    rng = random.Random(a.seed); imgs = sorted(primary); n2 = max(1, round(len(imgs) * a.double_frac)) if imgs else 0
    second = {im: L[(L.index(primary[im]) + 1) % len(L)] for im in rng.sample(imgs, n2)}
    by = {l: [] for l in L}
    for r in rows:
        by[primary[r["image"]]].append((r, "primary"))
        if r["image"] in second: by[second[r["image"]]].append((r, "second"))
    for l in L:
        d = P / l; (d / "images").mkdir(parents=True); (d / "labels").mkdir()
        with open(d / "pack.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["image", "person", "clip", "frame", "role"])
            for r, role in sorted(by[l], key=lambda t: t[0]["image"]):
                shutil.copy2(D / "images_all" / r["image"], d / "images" / r["image"]); lab = D / "labels_all" / (Path(r["image"]).stem + ".txt")
                if lab.exists(): shutil.copy2(lab, d / "labels" / lab.name)
                w.writerow([r["image"], r["person"], r["clip"], r["frame"], role])
        json.dump(dict(dataset=cfg["name"], labeler=l, label_box_px=cfg["label_box_px"], note="라벨 = 손톱 박스 (docs/labeling_rulebook_draft.md). 시험용 데이터셋이면 초안 박스가 없을 수 있음."), open(d / "pack.json", "w"), ensure_ascii=False, indent=1)
        shutil.make_archive(str(P / f"{l}_{KIND}"), "zip", d)   # zip 이름에 데이터셋 종류(TRAIN/TEST)를 붙여 서로 안 섞이게
    with open(P / "assignment.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["image", "primary", "second"]); [w.writerow([im, primary[im], second.get(im, "")]) for im in imgs]
    print(f"{cfg['name']}: 이미지 {len(imgs)}장, 이중 라벨 {len(second)}장 ({len(second) / max(1, len(imgs)):.0%}) → {rel(P)}")
    for l in L: print(f"  {l}: {len(by[l])}장 (primary {sum(1 for _, r in by[l] if r == 'primary')}, second {sum(1 for _, r in by[l] if r == 'second')}) → {rel(P / (l + '_' + KIND + '.zip'))}")


if __name__ == "__main__":
    main()
