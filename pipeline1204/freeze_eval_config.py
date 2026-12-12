"""[7a] 최종 평가 전에 설정을 고정(freeze)해 파일로 남긴다 → outputs/<NAME>/FROZEN_eval_config.json
기록: v3 d, YOLO 가중치 경로·sha256·min-conf(가중치 옆 min_conf.txt)·tip-shift·박스 없음 처리, 기준선 고정값, 지도 옵션, manifest·exclude·lock 라벨 해시, 선택 근거 파일, 시각.
이미 파일이 있으면 덮어쓰지 않는다 (--force 로만). 이 파일을 만든 뒤에는 어떤 값도 다시 고르지 않는다.
사용: .venv/bin/python pipeline1204/freeze_eval_config.py --v3-d 0.06 --yolo-weights model/fingertip_runs/day1204_full/weights/best.pt --yolo-shift 0"""
import argparse, hashlib, json, time
from common import *
import leafscore_rt as rt


def sha(p):
    h = hashlib.sha256(); h.update(Path(p).read_bytes()); return h.hexdigest()


def sha_dir(d):
    h = hashlib.sha256()
    for p in sorted(Path(d).glob("*.txt")): h.update(p.name.encode()); h.update(p.read_bytes())
    return h.hexdigest()


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--v3-d", type=float, required=True); ap.add_argument("--yolo-weights", required=True); ap.add_argument("--yolo-shift", type=float, required=True)
ap.add_argument("--yolo-fallback", default="none"); ap.add_argument("--force", action="store_true"); a = ap.parse_args()
out = RES / "FROZEN_eval_config.json"
if out.exists() and not a.force: sys.exit(f"이미 고정됨: {out}")
w = ROOT / a.yolo_weights; mc, mc_src = rt.resolve_min_conf(str(w), None)
assert "min_conf.txt" in mc_src, f"min_conf.txt 를 못 찾음 ({mc_src}) — choose-conf 결과가 가중치 옆에 있어야 함"
lockdir = ROOT / "data/processed/fingertip" / f"{NAME}_lock/labels_all"
FZ = dict(frozen_at=time.strftime("%Y-%m-%d %H:%M:%S"), v3_d=a.v3_d,
          yolo=dict(weights=a.yolo_weights, sha256=sha(w), min_conf=mc, min_conf_source=rel(mc_src), tip_shift=a.yolo_shift, fallback=a.yolo_fallback, gate_mode="immediate", imgsz=320),
          baseline=dict(BASELINE=rt.BASELINE, SKIN=rt.SKIN, ROI=rt.ROI, RELEASE_FRAMES=rt.RELEASE_FRAMES),
          map_options=json.load(open(Path(__file__).with_name("map_options.json"))),
          manifest_sha256=sha(OUT / "manifest.csv"), exclude_clips_sha256=sha(Path(__file__).with_name("exclude_clips.csv")),
          lock_labels_sha256=sha_dir(lockdir), lock_labels_n=len(list(lockdir.glob("*.txt"))),
          selection_evidence=dict(v3_d="outputs/day1204/choose_d.md (격자 확장 1205 절)", yolo_tip_shift="outputs/day1204/choose_d_yolo.md", min_conf="outputs/day1204/choose_conf.md", epochs="outputs/day1204/choose_epochs.md"),
          rule="선택은 train(p03·p04) 데이터로만, 이 파일 이후 재선택 금지. 평가 세트: lock(p01·p02), bright, dark.")
out.write_text(json.dumps(FZ, ensure_ascii=False, indent=1)); print(json.dumps(FZ, ensure_ascii=False, indent=1)[:1500])
