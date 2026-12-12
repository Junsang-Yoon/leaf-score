"""Pi 파일럿(2026-12-01, 팀원 촬영) 클립으로 d-이동이 Pi 화면에서도 효과 있는지 확인.
leafscore_rt.run() 을 그대로 돌리되 TipFinder 만 ShiftTipFinder(frac) 로 바꿔 끼운다 (판정 규칙 동일).
정답 = 파일명 부위. 지도 = regions_pi/pi_empty01 (자동 초안, 사람 확인 전). 클립 1개씩, 부위당 1클립뿐이라 참고용.
사용: python realtime/eval_pi_pilot_shift.py <파일럿 폴더> [frac ...]"""
import sys, types, collections
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "realtime")]
import leafscore_rt as rt
from tip_shift import ShiftTipFinder
P = Path(sys.argv[1]); FRACS = [float(x) for x in sys.argv[2:]] or [0.0, 0.04]
OUT = ROOT / "outputs/pi_pilot_shift"; OUT.mkdir(parents=True, exist_ok=True)
CODE = {"edge": "E", "vein": "V", "blade": "B"}
rmap = rt.RegionMap(str(ROOT / "data/processed/regions_pi/pi_empty01"))
rows = []
for frac in FRACS:
    rt.TipFinder = (lambda f: (lambda bg: ShiftTipFinder(bg, frac=f, leaf_len=rmap.length)))(frac)
    for clip in sorted(P.glob("*_*_*_0*.mp4")):
        side, reg, act = clip.stem.split("_")[:3]
        log = OUT / f"{clip.stem}__f{frac:.3f}.csv"
        a = types.SimpleNamespace(source=str(clip), regions=str(ROOT / "data/processed/regions_pi/pi_empty01"), bg_from=str(P / "empty_01.mp4"),
                                  bg_seconds=3.0, serial=None, heartbeat=0.5, baud=115200, arduino_log=None, log=str(log), show=False,
                                  lens_position=2.5, awb="indoor", colour_gains=None, lock_ae=False, script=False, person=None,
                                  snapshot=False, snap_dir=str(OUT / "snap"), verbose=False, stats_every=0)
        rt.run(a, quiet=True)
        d = pd.read_csv(log); dec = d.decision.astype(str)
        want = ("L" if side == "left" else "R") + CODE.get(reg, "?")
        on = dec[dec != "X"]
        r = {"frac": frac, "clip": clip.stem, "정답": want if act == "touch" else "X(소리 없어야)", "프레임": len(d),
             "소리 난 비율": round(len(on) / len(d), 3)}
        if act == "touch":
            r["맞은 부위 비율(소리 난 프레임 중)"] = round(float((on == want).mean()), 3) if len(on) else 0.0
            r["가장 오래 난 소리"] = on.value_counts().idxmax() if len(on) else "X"
        r["나온 판정"] = ", ".join(f"{k}:{v}" for k, v in dec.value_counts().items())
        rows.append(r); print(r, flush=True)
R = pd.DataFrame(rows); R.to_csv(OUT / "summary.csv", index=False)
