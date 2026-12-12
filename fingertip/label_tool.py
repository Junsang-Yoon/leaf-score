"""로컬 손톱 박스 라벨 확인·수정 도구 (OpenCV 창 하나, 외부 전송 없음). 초안 박스를 보고 손톱 위치를 클릭해 고친다.
라벨 = 손톱 전체를 감싸는 최소 박스 (docs/labeling_rulebook_draft.md). 직사각형 지원 (12/4). 초안은 정사각형(config/pack 의 label_box_px).
조작: 클릭 = 박스 중심을 그 점으로 이동(크기 유지) | **드래그 = 박스를 직접 그림(왼쪽 위↔오른쪽 아래 아무 방향)**
      [ / ] = 가로·세로 같이 작게/크게 | , / . = 가로 줄이기/늘이기 | ; / ' = 세로 줄이기/늘이기 (모두 4px 단위, 이 이미지만)
      d = 라벨 없음(손 없음/손톱이 안 보임) ↔ 초안 복원 토글
      스페이스 또는 n = 저장 후 다음 | p = 이전 | u = 초안으로 되돌리기 | q = 저장 후 종료
첫 실행 때 초안을 labels_draft/ 에 한 번 백업하고, 확인 상태는 reviewed.csv 에 기록한다 (image,status[ok|edited|none]).
사용 (둘 중 하나):
  envs/yolo/bin/python fingertip/label_tool.py fingertip/config_<이름>.yaml [--start-unreviewed]     # 연구실 전체 데이터(labels_all)
  envs/yolo/bin/python fingertip/label_tool.py <묶음 폴더> [--start-unreviewed]                      # 라벨러에게 나눠 준 묶음 (images/, labels/, pack.csv, pack.json)
주의: 이 GUI(창·마우스)는 헤드리스 환경에서 시험하지 못했다 (라벨 읽기·쓰기·묶음 로딩 함수만 시험).
"""
import csv, shutil, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cv2

def read_label(p, W, H):
    """YOLO txt 한 줄(0 cx cy w h, 0~1) → (cx, cy, w_px, h_px) 또는 None."""
    t = Path(p).read_text().split() if Path(p).exists() else []
    return (float(t[1]) * W, float(t[2]) * H, float(t[3]) * W, float(t[4]) * H) if len(t) >= 5 else None

def write_label(p, box, W, H):
    Path(p).write_text("" if box is None else f"0 {box[0] / W:.6f} {box[1] / H:.6f} {box[2] / W:.6f} {box[3] / H:.6f}\n")


class BoxEditor:
    """마우스·키 입력을 박스 (cx, cy, w, h) 로 바꾸는 부분 (창 없이 시험 가능). 클릭 = 중심 이동, 드래그 = 새 박스, 키 = 크기 조절."""
    DRAG_MIN = 4   # 이 거리(px) 이상 움직이면 드래그로 본다

    def __init__(self, default_side, W=1280, H=720):
        self.box = None; self.default = float(default_side); self.W = W; self.H = H; self._start = None; self._moved = False

    def down(self, x, y):
        self._start = (x, y); self._moved = False

    def move(self, x, y):
        if self._start is None: return
        x0, y0 = self._start
        if self._moved or max(abs(x - x0), abs(y - y0)) >= self.DRAG_MIN:
            self._moved = True; self.box = ((x0 + x) / 2, (y0 + y) / 2, max(4.0, abs(x - x0)), max(4.0, abs(y - y0)))

    def up(self, x, y):
        if self._start is None: return
        if self._moved: self.move(x, y)
        else:
            w, h = (self.box[2], self.box[3]) if self.box else (self.default, self.default)
            self.box = (float(x), float(y), w, h)
        self._start = None

    def key(self, k):
        """k: 문자. 박스가 있을 때만 크기 조절."""
        if self.box is None: return False
        cx, cy, w, h = self.box; st = 4.0
        if k == "[": w, h = w - st, h - st
        elif k == "]": w, h = w + st, h + st
        elif k == ",": w -= st
        elif k == ".": w += st
        elif k == ";": h -= st
        elif k == "'": h += st
        else: return False
        self.box = (cx, cy, max(4.0, w), max(4.0, h)); return True

def load_session(arg):
    """config yaml 이면 labels_all, 폴더면 묶음. 반환 dict(img_dir, lab_dir, draft_dir, rows, box, rev_path)"""
    p = Path(arg)
    if p.is_dir():
        meta = json.load(open(p / "pack.json")); rows = list(csv.DictReader(open(p / "pack.csv")))
        return dict(img_dir=p / "images", lab_dir=p / "labels", draft_dir=p / "labels_draft", rows=rows, box=float(meta["label_box_px"]), rev_path=p / "reviewed.csv")
    from fingertip.common import load_cfg, data_dir, read_manifest
    cfg = load_cfg(arg); D = data_dir(cfg)
    return dict(img_dir=D / "images_all", lab_dir=D / "labels_all", draft_dir=D / "labels_draft", rows=read_manifest(cfg), box=float(cfg["label_box_px"]), rev_path=D / "reviewed.csv")

def main():
    S = load_session(sys.argv[1]); rows = S["rows"]; box0 = S["box"]; S["lab_dir"].mkdir(exist_ok=True)
    if not S["draft_dir"].exists(): shutil.copytree(S["lab_dir"], S["draft_dir"])
    rev_path = S["rev_path"]; rev = {r["image"]: r["status"] for r in csv.DictReader(open(rev_path))} if rev_path.exists() else {}
    i = next((k for k, r in enumerate(rows) if r["image"] not in rev), 0) if "--start-unreviewed" in sys.argv else 0
    ed = BoxEditor(box0)
    def mouse(ev, x, y, *_):
        if ev == cv2.EVENT_LBUTTONDOWN: ed.down(x, y)
        elif ev == cv2.EVENT_MOUSEMOVE: ed.move(x, y)
        elif ev == cv2.EVENT_LBUTTONUP: ed.up(x, y)
    cv2.namedWindow("nail box label"); cv2.setMouseCallback("nail box label", mouse)
    while 0 <= i < len(rows):
        r = rows[i]; im = cv2.imread(str(S["img_dir"] / r["image"])); H, W = im.shape[:2]; lp = S["lab_dir"] / (Path(r["image"]).stem + ".txt")
        draft = read_label(S["draft_dir"] / lp.name, W, H); ed.box = read_label(lp, W, H); ed.W, ed.H = W, H
        while True:
            v = im.copy(); b = ed.box
            if b: cv2.rectangle(v, (int(b[0] - b[2] / 2), int(b[1] - b[3] / 2)), (int(b[0] + b[2] / 2), int(b[1] + b[3] / 2)), (0, 255, 255), 2)
            cv2.putText(v, f"{i + 1}/{len(rows)} {r.get('person', '')} {r.get('clip', '')} f{r.get('frame', '')} [{rev.get(r['image'], 'todo')}] {'(NO LABEL)' if b is None else 'box %dx%d' % (b[2], b[3])}", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.imshow("nail box label", v); k = cv2.waitKey(20) & 0xFF
            if k == ord("d"): ed.box = None if ed.box else draft
            elif k == ord("u"): ed.box = draft
            elif k != 255 and chr(k) in "[],.;'" and ed.key(chr(k)): pass
            elif k in (ord(" "), ord("n"), ord("p"), ord("q")):
                write_label(lp, ed.box, W, H)
                same = draft is not None and ed.box is not None and all(abs(a - c) < 0.5 for a, c in zip(ed.box, draft))
                rev[r["image"]] = "none" if ed.box is None else ("ok" if same else "edited")
                i = {ord(" "): i + 1, ord("n"): i + 1, ord("p"): i - 1, ord("q"): -1}[k]
                with open(rev_path, "w", newline="") as fh:    # 저장할 때마다 기록 (중간에 창을 닫아도 남음)
                    w = csv.writer(fh); w.writerow(["image", "status"]); w.writerows(rev.items())
                break
    cv2.destroyAllWindows(); print("저장:", rev_path, "| 확인", len(rev), "/", len(rows))

if __name__ == "__main__":
    main()
