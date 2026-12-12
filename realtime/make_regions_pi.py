"""Pi 파일럿(empty_01) 부위 지도 자동 초안. 확정 아님: 사람 확인 후에만 사용. 최종 잎으로 바꾸면 다시 만든다.
라벨: 0 잎 밖, 1 가장자리, 2 잎맥, 3 잎면. 잎 ID: 1=왼쪽, 2=오른쪽. 폭 규칙은 config.yaml regions_rule (가장자리 5%, 잎맥 ±4% × 잎 길이)."""
import argparse, json, sys, cv2, numpy as np
from pathlib import Path
root = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(description="손 없이 잎만 찍은 이미지/mp4 -> 부위 지도 자동 초안. 인자 없이 쓰면 이전과 같이 data/processed/regions_pi 에 씀.")
ap.add_argument("ref", nargs="?", default=str(root/"outputs/pilot_pi/ref_empty_01.jpg"), help="이미지(jpg/png) 또는 mp4(프레임 중앙값으로 배경 이미지를 만듦)")
ap.add_argument("--out-dir", default=str(root/"data/processed/regions_pi"), help="지도 저장 폴더 (기본 regions_pi: 새 잎이면 반드시 다른 폴더를 줄 것)")
ap.add_argument("--review-dir", default=str(root/"outputs/review/regions_pi"), help="확인용 이미지 폴더")
ap.add_argument("--name", default="pi_empty01", help="파일 접두 (<name>__label.npy 등). 실시간 --regions 기본값이 pi_empty01 이므로 새 폴더에서도 이 이름을 쓰면 --regions <폴더>/pi_empty01 로 그대로 쓸 수 있음")
ap.add_argument("--force", action="store_true", help="이미 있는 지도 파일을 덮어쓰기 허용 (기본: 있으면 중단)")
ap.add_argument("--leaf-hsv", nargs="?", const="15,70,90,60", default=None, metavar="H0,H1,S0,V0",
                help="잎 색 범위 넓히기(시든 갈색·노란 부분 포함): 기본 초록 판정에 'HSV 색상 H0–H1(OpenCV 0–180), 채도 ≥S0, 명도 ≥V0' 영역을 더함. 값 없이 쓰면 15,70,90,60 (이 장면의 배경 H≈83–87·S≈45 와 겹치지 않게 정함; 시든 잎 영상으로는 아직 확인 못 함). 주황 테이블·구리가 ROI 안에 있으면 같이 잡힐 수 있으니 확인 그림을 볼 것")
ap.add_argument("--no-hull", action="store_true", help="볼록껍질 대신 잎 윤곽 그대로 사용 (하트 모양 잎의 오목한 곳 보존). 구리 격자·테이프로 윤곽이 파이는 장면에서는 쓰지 말 것")
ap.add_argument("--midrib-L", default=None, metavar="x1,y1,x2,y2", help="왼쪽 잎 주맥을 두 점(영상 좌표 px)으로 직접 지정 (자동 PCA 주맥 대신). 확인 그림의 격자 좌표로 읽는다")
ap.add_argument("--midrib-R", default=None, metavar="x1,y1,x2,y2", help="오른쪽 잎 주맥 직접 지정")
ap.add_argument("--open-px", type=int, default=5, help="잎 마스크의 열림 연산(opening) 커널 한 변(px). 기본 5 = 이전과 같음. 잎과 가는 띠로 이어진 배경 덩어리(테이프·브레드보드 등)가 같이 잡힐 때 키워서(예 15–25) 떼어 낸다. 너무 키우면 톱니·잎끝이 깎임")
ap.add_argument("--grid", action="store_true", help="확인 그림에 100px 좌표 격자와 눈금 숫자를 그린다 (주맥 좌표를 읽을 때)")
args = ap.parse_args()
def _parse(txt, n, name):
    try:
        v = [float(t) for t in txt.split(",")]
        assert len(v) == n
        return v
    except Exception:
        sys.exit(f"{name} 형식 이상: '{txt}' ({n}개 숫자를 쉼표로)")
LEAF_HSV = _parse(args.leaf_hsv, 4, "--leaf-hsv") if args.leaf_hsv else None
MIDRIB = {"L": _parse(args.midrib_L, 4, "--midrib-L") if args.midrib_L else None, "R": _parse(args.midrib_R, 4, "--midrib-R") if args.midrib_R else None}
ref_path = Path(args.ref)
ROI = {"L": (240, 150, 560, 600), "R": (820, 170, 1160, 620)}
OUTD = Path(args.out_dir); REVD = Path(args.review_dir); NAME = args.name
if (OUTD/f"{NAME}__label.npy").exists() and not args.force:
    sys.exit(f"이미 있음: {OUTD/(NAME+'__label.npy')} — 덮어쓰지 않음. 다른 --out-dir 을 주거나 --force.")
OUTD.mkdir(parents=True, exist_ok=True); REVD.mkdir(parents=True, exist_ok=True)
if ref_path.suffix.lower() in (".mp4", ".mov", ".h264"):
    cap = cv2.VideoCapture(str(ref_path)); fr = []; i = 0
    while True:
        ok, im = cap.read()
        if not ok: break
        if i % 4 == 0: fr.append(im)
        i += 1
    if not fr: sys.exit(f"영상을 읽지 못함: {ref_path}")
    ref = np.median(np.stack(fr), axis=0).astype(np.uint8); cv2.imwrite(str(OUTD/f"{NAME}__bg_median.jpg"), ref)   # make_bg_median.py 와 같은 방식
else:
    ref = cv2.imread(str(ref_path))
    if ref is None: sys.exit(f"이미지를 읽지 못함: {ref_path}")
H, W = ref.shape[:2]
lab = cv2.cvtColor(ref, cv2.COLOR_BGR2Lab)   # 잎 = Lab a* 가 뚜렷이 음수(초록), 검은 받침대·주황 테이블·구리 격자는 아님
green = (((lab[..., 1].astype(int) - 128) < -9) & (lab[..., 0] > 40)).astype(np.uint8) * 255
if LEAF_HSV is not None:   # 시든 부분: 기본 초록 판정 + 넓힌 HSV 범위의 합집합
    hsv = cv2.cvtColor(ref, cv2.COLOR_BGR2HSV)
    wide = (hsv[..., 0] >= LEAF_HSV[0]) & (hsv[..., 0] <= LEAF_HSV[1]) & (hsv[..., 1] >= LEAF_HSV[2]) & (hsv[..., 2] >= LEAF_HSV[3])
    green = np.maximum(green, wide.astype(np.uint8) * 255)
label = np.zeros((H, W), np.uint8); leafmap = np.zeros((H, W), np.uint8); info = {}
for lid, (side, (x0, y0, x1, y1)) in enumerate(ROI.items(), start=1):
    m = np.zeros_like(green); m[y0:y1, x0:x1] = green[y0:y1, x0:x1]
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((args.open_px, args.open_px), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs or cv2.contourArea(max(cs, key=cv2.contourArea)) < 2000: sys.exit(f"잎 검출 실패: {side} 영역 {ROI[side]} 에서 초록 영역을 못 찾음 (잎 위치가 ROI 밖이거나 조명 문제). 지도를 저장하지 않음.")
    c = max(cs, key=cv2.contourArea)
    if not args.no_hull: c = cv2.convexHull(c)   # 구리 격자·테이프 때문에 윤곽이 파이므로 볼록껍질 (--no-hull 이면 윤곽 그대로)
    lm = np.zeros((H, W), np.uint8); cv2.drawContours(lm, [c], -1, 255, -1)
    pts = c.reshape(-1, 2).astype(np.float32); mean, ev = cv2.PCACompute(pts, mean=None); axis, ctr = ev[0], mean[0]
    proj = (pts - ctr) @ axis; p_min, p_max = ctr + axis*proj.min(), ctr + axis*proj.max(); length = float(proj.max() - proj.min())
    a, b = (p_min, p_max) if p_min[1] > p_max[1] else (p_max, p_min)   # a = 잎자루(아래, y 큼), b = 잎끝(위)
    mid_src = "auto_pca"
    if MIDRIB[side] is not None:   # 주맥 두 점 직접 지정 (길이·띠 폭은 위에서 잰 잎 길이 그대로)
        q = np.array(MIDRIB[side], np.float32).reshape(2, 2); a, b = (q[0], q[1]) if q[0][1] >= q[1][1] else (q[1], q[0]); mid_src = "manual"
    w_edge = max(2, int(round(0.05*length))); w_vein = max(2, int(round(0.04*length)))
    inner = cv2.erode(lm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*w_edge+1, 2*w_edge+1)))
    edge = (lm > 0) & (inner == 0); vl = np.zeros((H, W), np.uint8); cv2.line(vl, tuple(int(v) for v in a), tuple(int(v) for v in b), 255, 2*w_vein+1)
    vein = (vl > 0) & (lm > 0) & ~edge; blade = (lm > 0) & ~edge & ~vein
    label[blade] = 3; label[vein] = 2; label[edge] = 1; leafmap[lm > 0] = lid
    info[side] = {"leaf_id": lid, "length_px": round(length, 1), "w_edge_px": w_edge, "w_vein_px": w_vein, "midrib": [a.tolist(), b.tolist()], "roi": [x0, y0, x1, y1], "draft": "auto_hsv_pca_" + ("contour" if args.no_hull else "hull") + ("_wide_hsv" if LEAF_HSV is not None else ""), "midrib_source": mid_src}
np.save(OUTD/f"{NAME}__label.npy", label); np.save(OUTD/f"{NAME}__leafmap.npy", leafmap)
json.dump({"source": str(ref_path.relative_to(root)) if ref_path.is_relative_to(root) else str(ref_path), "image_size": [W, H], "leaves": info, "status": "초안, 사람 확인 전", "options": {"leaf_hsv": LEAF_HSV, "no_hull": args.no_hull, "open_px": args.open_px, "midrib_L": MIDRIB["L"], "midrib_R": MIDRIB["R"]}}, open(OUTD/f"{NAME}__regions.json", "w"), indent=1)
# 확인용 이미지
COL = {1: (0, 0, 255), 2: (0, 200, 0), 3: (255, 120, 0)}; ov = ref.copy()
for c_, col in COL.items(): ov[label == c_] = col
img = cv2.addWeighted(ref, 0.55, ov, 0.45, 0); img[label == 0] = ref[label == 0]
for i, (n, c_) in enumerate((("edge", 1), ("vein", 2), ("blade", 3))):
    y = 30 + i*32; cv2.rectangle(img, (15, y-20), (45, y+6), COL[c_], -1); cv2.putText(img, n, (55, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
cv2.putText(img, "outside leaf = no color | DRAFT (not confirmed) | L=left leaf R=right leaf", (15, H-15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
def draw_grid(im):
    """100px 간격 좌표 격자 (영상 좌표 그대로: --midrib-L/R 에 넣을 x,y 를 읽는 용도)"""
    for gx in range(0, W, 100):
        cv2.line(im, (gx, 0), (gx, H - 1), (255, 255, 255), 1); cv2.putText(im, str(gx), (gx + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    for gy in range(0, H, 100):
        cv2.line(im, (0, gy), (W - 1, gy), (255, 255, 255), 1); cv2.putText(im, str(gy), (2, gy - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    return im
if args.grid: draw_grid(img)
cv2.imwrite(str(REVD/f"{NAME}.jpg"), img)
# 윤곽·잎맥 선·띠 경계를 선으로 겹친 확인용 이미지 (2번째 확인 그림)
ln = ref.copy()
for lid in (1, 2):
    cs_, _ = cv2.findContours((leafmap == lid).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(ln, cs_, -1, (0, 255, 255), 2)   # 노랑: 잎 윤곽
    ie = ((label == 2) | (label == 3)) & (leafmap == lid); cs_, _ = cv2.findContours(ie.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(ln, cs_, -1, (0, 0, 255), 1)   # 빨강: 가장자리 띠 안쪽 경계
    vv = (label == 2) & (leafmap == lid); cs_, _ = cv2.findContours(vv.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(ln, cs_, -1, (0, 255, 0), 1)   # 초록: 잎맥 띠
for sd, v in info.items():
    cv2.line(ln, tuple(int(t) for t in v["midrib"][0]), tuple(int(t) for t in v["midrib"][1]), (255, 0, 255), 1)   # 보라: 잎맥 중심선
    cv2.putText(ln, f"{sd} len={v['length_px']}px edge={v['w_edge_px']} vein=+-{v['w_vein_px']}", (v["roi"][0], v["roi"][1]-8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.rectangle(ln, tuple(v["roi"][:2]), tuple(v["roi"][2:]), (120, 120, 120), 1)
cv2.putText(ln, "yellow=leaf outline red=edge-band inner border green=vein band magenta=midrib gray=ROI | DRAFT", (15, H-15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
if args.grid: draw_grid(ln)
cv2.imwrite(str(REVD/f"{NAME}_lines.jpg"), ln)
print({k: (v["length_px"], v["w_edge_px"], v["w_vein_px"]) for k, v in info.items()})
