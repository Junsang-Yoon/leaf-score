"""손끝 찾는 방법(tip source) × 조명 조건 × Pi 클립을 실제 실시간 판정 경로(leafscore_rt.run)로 돌려 비교하는 틀.
YOLO 학습이 끝나면 '--src yolo:<best.pt>' 만 추가하면 기준선과 같은 조건으로 바로 비교된다.

손끝 방법 (--src, 여러 개 가능)
  bg               기존 배경차분 TipFinder (기준선)
  bgshift:<frac>   배경차분 + d-이동 (d = frac × 잎 길이)
  yolo:<weights>   realtime/tip_yolo.YoloTipFinder (학습한 손끝 모델)
조명 (--light): normal dim bright warm cool — 배경(빈 화면)은 원래 조명, 손 영상만 바꿈 (tools/stress_light.py 와 같은 배율)
판정 규칙·지도·고정값은 leafscore_rt 그대로. 정답 = 파일명. 영상 변형본은 임시 폴더에만 쓰고 원본은 읽기만.

사용: python realtime/eval_tipsource.py <Pi 클립 폴더> --src bg bgshift:0.04 [yolo:...] [--light normal bright warm]
결과: outputs/eval_tipsource/summary.csv, by_source.csv"""
import argparse, sys, types, tempfile
from pathlib import Path
import cv2, numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "realtime")]
import leafscore_rt as rt

GAIN = {"normal": None, "dim": (0.7, 0.7, 0.7), "bright": (1.3, 1.3, 1.3), "warm": (0.85, 1.0, 1.15), "cool": (1.15, 1.0, 0.85)}   # B,G,R
CODE = {"edge": "E", "vein": "V", "blade": "B"}
REGIONS = ROOT / "data/processed/regions_pi/pi_empty01"
_ORIG_TF = rt.TipFinder


def make_finder(src, leaf_len):
    if src == "bg": return _ORIG_TF
    if src.startswith("bgshift:"):
        from tip_shift import ShiftTipFinder
        f = float(src.split(":")[1]); return lambda bg: ShiftTipFinder(bg, frac=f, leaf_len=leaf_len)
    if src.startswith("yolo:"):
        from tip_yolo import YoloTipFinder
        w = src.split(":", 1)[1]; return lambda bg: YoloTipFinder(bg, weights=w)
    raise SystemExit(f"모르는 --src {src}")


def relight(src_path, gain, tmp):
    if gain is None: return src_path
    out = Path(tmp) / f"{Path(src_path).stem}__{'_'.join(map(str, gain))}.mp4"
    if out.exists(): return out
    cap = cv2.VideoCapture(str(src_path)); fps = cap.get(cv2.CAP_PROP_FPS) or 30; w = None; g = np.array(gain, np.float32)
    while True:
        ok, im = cap.read()
        if not ok: break
        if w is None: w = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (im.shape[1], im.shape[0]))
        w.write(np.clip(im.astype(np.float32) * g, 0, 255).astype(np.uint8))
    cap.release(); w.release(); return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips"); ap.add_argument("--src", nargs="+", default=["bg", "bgshift:0.04"])
    ap.add_argument("--light", nargs="+", default=list(GAIN)); ap.add_argument("--bg-video", default=None)
    ap.add_argument("--out", default=str(ROOT / "outputs/eval_tipsource"))
    a = ap.parse_args(); P = Path(a.clips); OUT = Path(a.out); (OUT / "logs").mkdir(parents=True, exist_ok=True)
    rmap = rt.RegionMap(str(REGIONS)); bgv = Path(a.bg_video) if a.bg_video else P / "empty_01.mp4"
    clips = sorted(P.glob("*_*_*_0*.mp4")); rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for light in a.light:
            for src in a.src:
                rt.TipFinder = make_finder(src, rmap.length)
                for clip in clips:
                    side, reg, act = clip.stem.split("_")[:3]
                    tag = src.replace(":", "-").replace("/", "_")[-40:]
                    log = OUT / "logs" / f"{light}__{tag}__{clip.stem}.csv"
                    ns = types.SimpleNamespace(source=str(relight(clip, GAIN[light], tmp)), regions=str(REGIONS), bg_from=str(bgv), bg_seconds=3.0,
                                               serial=None, heartbeat=0.5, baud=115200, arduino_log=None, log=str(log), show=False, lens_position=2.5,
                                               awb="indoor", colour_gains=None, lock_ae=False, script=False, person=None, snapshot=False,
                                               snap_dir=str(OUT / "snap"), verbose=False, stats_every=0)
                    rt.run(ns, quiet=True)
                    d = pd.read_csv(log); dec = d.decision.astype(str); on = dec[dec != "X"]
                    want = (("L" if side == "left" else "R") + CODE[reg]) if act == "touch" else "X"
                    top = on.value_counts().idxmax() if len(on) else "X"
                    rows.append({"light": light, "src": src, "clip": clip.stem, "want": want, "hand_found": round(float(d.hand_found.mean()), 3),
                                 "sound_frac": round(len(on) / len(d), 3), "top": top, "clip_ok": int(top == want),
                                 "correct_frac_of_sound": round(float((on == want).mean()), 3) if (act == "touch" and len(on)) else None,
                                 "proc_ms_med": round(float(d.proc_ms.median()), 2)})
                    print(rows[-1], flush=True)
    rt.TipFinder = _ORIG_TF
    R = pd.DataFrame(rows); R.to_csv(OUT / "summary.csv", index=False)
    g = R.groupby(["src", "light"]).agg(clips_ok=("clip_ok", "sum"), clips=("clip_ok", "size"), hand_found=("hand_found", "mean")).reset_index()
    g["clips_ok"] = g.clips_ok.astype(str) + "/" + g.clips.astype(str); g = g.drop(columns="clips"); g["hand_found"] = g.hand_found.round(3)
    g.to_csv(OUT / "by_source.csv", index=False); print(g.to_string(index=False))


if __name__ == "__main__":
    main()
