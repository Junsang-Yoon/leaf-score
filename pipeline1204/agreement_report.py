"""이중 라벨 일치도 상세 보고 (중심 거리와 IoU를 따로 해석) + 불일치 contact sheet.
- 쌍 = assignment.csv 의 이중 라벨 이미지 중 두 묶음 라벨이 모두 있는 것. 그룹: --actual 로 실제 라벨러가 같으면 same_person(같은 사람 재현성), 다르면 between_persons(사람 간), --actual 이 없으면 all.
- 보고: 손 있음/없음 판단 일치(한쪽만 none 인 수), 중심 거리 중앙값·90백분위·최대·≤6px 비율, IoU 중앙값·≥0.5 비율, '위치만' IoU(두 박스를 같은 크기로 맞춘 IoU: 크기 차이를 뺀 위치 일치), 기본 크기(32×32) 박스 비율과 기본 크기 쌍/조절한 쌍 따로,
  합격선(12/4 결정: 중심 거리 중앙값 ≤ 6px 그리고 IoU ≥ 0.5 비율 ≥ 90%) 통과 여부.
- 해석 주의: 중심 거리는 위치만, IoU 는 위치와 크기를 같이 본다. 한쪽 박스가 대부분 기본 크기(32×32)로 고정이면 IoU 는 다른 쪽 박스 크기에 크게 좌우되므로 위치 일치는 중심 거리·위치만 IoU 로 읽는다.
사용: .venv/bin/python pipeline1204/agreement_report.py <config yaml> <묶음 폴더> <묶음 폴더> [--actual 묶음=사람 ...] [--tag test|train] """
import argparse, json
import numpy as np, cv2
from common import *
from fingertip.common import load_cfg, data_dir

W, H = 1280, 720


def box(p):
    t = Path(p).read_text().split() if Path(p).exists() else []
    return (float(t[1]) * W, float(t[2]) * H, float(t[3]) * W, float(t[4]) * H) if len(t) >= 5 else None


def iou(a, b):
    ax0, ay0, ax1, ay1 = a[0] - a[2] / 2, a[1] - a[3] / 2, a[0] + a[2] / 2, a[1] + a[3] / 2; bx0, by0, bx1, by1 = b[0] - b[2] / 2, b[1] - b[3] / 2, b[0] + b[2] / 2, b[1] + b[3] / 2
    iw, ih = max(0, min(ax1, bx1) - max(ax0, bx0)), max(0, min(ay1, by1) - max(ay0, by0)); i = iw * ih
    return i / (a[2] * a[3] + b[2] * b[3] - i) if i > 0 else 0.0


dflt = lambda b: abs(b[2] - 32) < 0.6 and abs(b[3] - 32) < 0.6


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config"); ap.add_argument("packs", nargs="+"); ap.add_argument("--actual", nargs="*", default=[]); ap.add_argument("--tag", default="")
    a = ap.parse_args(); cfg = load_cfg(a.config); D = data_dir(cfg); actual = dict(x.split("=", 1) for x in a.actual)
    P = {json.load(open(Path(p) / "pack.json"))["labeler"]: Path(p) for p in a.packs}
    asg = list(csv.DictReader(open(D / "label_packs/assignment.csv"))); groups = {}
    for r in asg:
        if not r["second"] or r["primary"] not in P or r["second"] not in P: continue
        stem = Path(r["image"]).stem; x = box(P[r["primary"]] / "labels" / (stem + ".txt")); y = box(P[r["second"]] / "labels" / (stem + ".txt"))
        g = "all" if not actual else ("same_person" if actual.get(r["primary"], r["primary"]) == actual.get(r["second"], r["second"]) else "between_persons")
        groups.setdefault(g, []).append((r["image"], r["primary"], r["second"], x, y))
    out = RES / "label_agreement" / cfg["name"]; out.mkdir(parents=True, exist_ok=True); (RES / "label_review").mkdir(parents=True, exist_ok=True); L = [f"# 이중 라벨 일치도 상세 ({cfg['name']})", ""]
    for g, prs in sorted(groups.items()):
        both = [(i, p, s, x, y) for i, p, s, x, y in prs if x and y]; one = [(i, p, s, x, y) for i, p, s, x, y in prs if bool(x) != bool(y)]; nn = [t for t in prs if not t[3] and not t[4]]
        title = {"all": "전체 이중 라벨 쌍", "between_persons": "사람 간 일치도", "same_person": "같은 사람 재현성"}[g]
        L += [f"## {title} ({g}): 쌍 {len(prs)}개", ""]
        L += [f"- 묶음 조합: {sorted({(p, s) for _, p, s, _, _ in prs})} " + (f"(실제 라벨러 {[(actual.get(p, p), actual.get(s, s)) for p, s in sorted({(p, s) for _, p, s, _, _ in prs})]})" if actual else ""),
              f"- **손 있음/없음 판단 일치**: 둘 다 박스 {len(both)}, 둘 다 없음 {len(nn)}, **한쪽만 none {len(one)}** → 일치율 {(len(both) + len(nn)) / len(prs):.3f}"]
        if not both: L += ["", "(둘 다 박스가 있는 쌍이 없음)", ""]; continue
        d = np.array([np.hypot(x[0] - y[0], x[1] - y[1]) for _, _, _, x, y in both]); io = np.array([iou(x, y) for _, _, _, x, y in both]); iop = np.array([iou(x, (y[0], y[1], x[2], x[3])) for _, _, _, x, y in both])
        frac_union = float(np.sum(io >= 0.5)) / (len(both) + len(one)); ok = np.median(d) <= 6 and frac_union >= 0.9
        L += [f"- **중심 거리** (위치만): 중앙값 {np.median(d):.1f}px, 90백분위 {np.percentile(d, 90):.1f}px, 최대 {d.max():.1f}px, ≤6px 비율 {(d <= 6).mean():.3f}",
              f"- **IoU** (위치+크기): 중앙값 {np.median(io):.3f}, ≥0.5 비율 {(io >= 0.5).mean():.3f} ({(io >= 0.5).sum()}/{len(io)}), 최소 {io.min():.3f}; 한쪽만 none 쌍까지 분모에 넣으면 {frac_union:.3f}",
              f"- **위치만 IoU** (한쪽 박스 크기에 다른 쪽을 맞춘 IoU = 크기 차이를 뺀 값): 중앙값 {np.median(iop):.3f}, ≥0.5 비율 {(iop >= 0.5).mean():.3f}",
              f"- **합격선(중심 거리 중앙값 ≤ 6px 그리고 IoU≥0.5 비율 ≥ 90%)**: {'**통과**' if ok else '**미달**'}"]
        for who in sorted({p for _, p, _, _, _ in both} | {s for _, _, s, _, _ in both}):
            bs = [b for _, p, s, x, y in both for nm, b in ((p, x), (s, y)) if nm == who]
            L.append(f"- 묶음 `{who}` 박스 (이 쌍들 안): {len(bs)}개 중 기본 32×32 {sum(map(dflt, bs))}개 ({sum(map(dflt, bs)) / len(bs):.0%}), 가로 {np.median([b[2] for b in bs]):.0f} / 세로 {np.median([b[3] for b in bs]):.0f} (중앙값)")
        dd = np.array([dflt(x) or dflt(y) for _, _, _, x, y in both]); bothd = np.array([dflt(x) and dflt(y) for _, _, _, x, y in both])
        L += ["", "| 쌍 구분 | 쌍 수 | 중심 거리 중앙값 | IoU 중앙값 | IoU≥0.5 비율 | 위치만 IoU 중앙값 |", "|---|---|---|---|---|---|"]
        for nm, m in (("둘 다 기본 크기(32×32)", bothd), ("한쪽이라도 크기를 조절", ~bothd)):
            if m.sum(): L.append(f"| {nm} | {m.sum()} | {np.median(d[m]):.1f}px | {np.median(io[m]):.3f} | {(io[m] >= 0.5).mean():.3f} | {np.median(iop[m]):.3f} |")
        L += ["", "IoU<0.5 쌍 (위치는 가깝지만 크기가 다른 경우가 많은지 확인):", "", "| 이미지 | 중심 거리 | IoU | 박스 A(가로×세로) | 박스 B |", "|---|---|---|---|---|"]
        for k in np.argsort(io):
            if io[k] >= 0.5: break
            i, p, s, x, y = both[k]; L.append(f"| {i[:60]} | {d[k]:.1f}px | {io[k]:.2f} | {x[2]:.0f}×{x[3]:.0f} ({p}) | {y[2]:.0f}×{y[3]:.0f} ({s}) |")
        L.append("")
        # contact sheet: IoU 낮은 순 15개 + 한쪽만 none 전부
        sel = [(io[k], d[k], *both[k][0:1], both[k][3], both[k][4]) for k in np.argsort(io)[:15]] + [(-1, -1, i, x, y) for i, _, _, x, y in one]; tiles = []
        for v, dd_, img, x, y in sel:
            im = cv2.imread(str(D / "images_all" / img)); c = x or y; x0 = int(min(max(c[0] - 90, 0), W - 180)); y0 = int(min(max(c[1] - 90, 0), H - 180)); crop = im[y0:y0 + 180, x0:x0 + 180].copy()
            for bx, col in ((x, (0, 255, 255)), (y, (255, 0, 255))):
                if bx: cv2.rectangle(crop, (int(bx[0] - bx[2] / 2 - x0), int(by_ := bx[1] - bx[3] / 2 - y0)), (int(bx[0] + bx[2] / 2 - x0), int(bx[1] + bx[3] / 2 - y0)), col, 1)
            crop = cv2.resize(crop, (300, 300), interpolation=cv2.INTER_CUBIC); cv2.putText(crop, f"IoU {v:.2f} d {dd_:.1f}px" if v >= 0 else "one-sided none", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
            pp = img.split("__"); cv2.putText(crop, pp[2].replace("_leafA", "")[:30] + " " + pp[3][:6], (4, 294), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1); cv2.putText(crop, "yellow=A(primary) magenta=B(second)", (4, 282), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (200, 200, 200), 1); tiles.append(crop)
        while len(tiles) % 5: tiles.append(np.zeros((300, 300, 3), np.uint8))
        sp = RES / "label_review" / f"{a.tag or cfg['name']}_disagreement_{g}.jpg"; cv2.imwrite(str(sp), np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)])); L += [f"contact sheet (IoU 낮은 순 15 + 한쪽만 none): `{rel(sp)}`", ""]
    (out / "report.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
