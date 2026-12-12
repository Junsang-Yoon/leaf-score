"""StreamRule 단위 테스트 (합성 라벨열). 실행: .venv/bin/python realtime/test_rule.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from baseline.overlap_rule import detect_events
import json, tempfile
import numpy as np, cv2
from realtime.leafscore_rt import StreamRule, decision_str, DualTracker, state_line, PostcardReceiver, RegionMap, TipFinder, BASELINE

def run(seq, fps=30, hold=True, speed=None):
    r = StreamRule(fps, hold=hold); out = []
    for i, k in enumerate(seq):
        ratios = None if k is None else {k: 1.0}
        out.append(decision_str(r.update(ratios, True if speed is None else speed[i])))
    return out

E, V = ("L", "edge"), ("L", "vein")
# 진입 대기 6프레임 + T 3프레임 → 9번째 프레임에서 판정 (프레임 번호 8)
d = run([E] * 20); assert d[7] == "X" and d[8] == "LE" and d[-1] == "LE", d
# 오프라인 규칙과 같은 시점: 같은 라벨열에서 이벤트가 생기는 최소 길이
for n in range(1, 14):
    off = detect_events([E[1]] * n, [True] * n, 1/30, 0.1, entry=True, entry_s=0.2, refire=True)
    on = run([E] * n)[-1] != "X"
    assert bool(off) == on, (n, off, on)
# 짧게 스치면 판정 없음
assert set(run([E] * 6 + [None] * 10)) == {"X"}
# 같은 부위에서 잠깐 None 이 껴도 한 이벤트로 유지 (release 5프레임 미만)
d = run([E] * 12 + [None] * 3 + [E] * 5); assert d.count("LE") == len(d) - 8 and "X" not in d[8:], d
# release 이상 비면 X, 다시 들어오면 새 이벤트(진입 대기부터 다시)
d = run([E] * 12 + [None] * 6 + [E] * 12); assert d[17] == "X" and d[18 + 7] == "X" and d[18 + 8] == "LE", d
# 다른 부위로 옮기면 X 를 거치지 않고 새 부위가 조건을 채울 때 바로 바뀜 (hold=False 는 첫 버전: X 를 거침)
d = run([E] * 12 + [V] * 12); assert d[11] == "LE" and "X" not in d[11:] and d[12 + 7] == "LE" and d[12 + 8] == "LV", d
d = run([E] * 12 + [V] * 12, hold=False); assert d[12] == "X" and d[12 + 8] == "LV", d
# 판정이 켜진 뒤 같은 부위 안에서 속도 조건이 실패해도 X 가 되지 않음 (hold=False 는 5프레임 뒤 X)
sp = [True] * 12 + [False] * 15 + [True] * 3
d = run([E] * 30, speed=sp); assert "X" not in d[8:], d
d = run([E] * 30, speed=sp, hold=False); assert "X" in d[12:], d
# 속도 실패는 진입에는 여전히 불리하게 작용 (진입 판정 그대로)
assert set(run([E] * 30, speed=[False] * 30)) == {"X"}
# 다른 부위 안에서 속도 실패만 이어지면 새 부위로 전환하지 못하고 기존 판정 유지
d = run([E] * 12 + [V] * 12, speed=[True] * 12 + [False] * 12); assert set(d[8:]) == {"LE"}, d
# 부위 밖(None) 5프레임 이상이면 X
d = run([E] * 12 + [None] * 5); assert d[-1] == "X" and d[-2] == "LE", d
# 속도 조건(ok=False)이면 진입 라벨 없음 처리
r = StreamRule(30); assert all(decision_str(r.update({E: 1.0}, False)) == "X" for _ in range(30))
# θ 미만이면 라벨 없음
r = StreamRule(30); assert all(decision_str(r.update({E: 0.2}, True)) == "X" for _ in range(30))
print("StreamRule 단위 테스트 통과")

# ---------------- dual: 잎마다 따로 판정 (실제 Pi 지도 사용) ----------------
rmap = RegionMap(str(Path(__file__).resolve().parents[1] / "data/processed/regions_pi/pi_empty01"))
def find_pt(leaf, reg):
    ys, xs = np.nonzero(rmap.masks[(leaf, reg)])
    for y, x in sorted(zip(ys, xs), key=lambda p: (p[0] * 7919 + p[1] * 104729) % 1009)[:4000]:
        r = rmap.ratios_side(int(x), int(y), BASELINE["k"], leaf)
        if max(r, key=r.get) == (leaf, reg) and r[(leaf, reg)] >= 0.6:
            return int(x), int(y)
    raise AssertionError((leaf, reg))
pL, pR = find_pt("L", "edge"), find_pt("R", "vein")
tr = DualTracker(30, rmap)
for _ in range(20):
    act, _d = tr.update_tips({"L": pL, "R": pR})
assert state_line(act) == "STATE,LE,RV", state_line(act)               # 두 잎이 각자 판정
for _ in range(3): act, _d = tr.update_tips({"L": pL, "R": None})
assert state_line(act) == "STATE,LE,RV"                                 # 오른쪽 손 없음 3프레임: 아직 유지 (release 5프레임)
for _ in range(3): act, _d = tr.update_tips({"L": pL, "R": None})
assert state_line(act) == "STATE,LE,X", state_line(act)                 # 오른쪽만 X, 왼쪽은 그대로 (잎별 독립)
for _ in range(20): act, _d = tr.update_tips({"L": None, "R": None})
assert state_line(act) == "STATE,X,X"
# 한 잎에서 다른 잎의 부위가 나오지 않음: 왼쪽 ROI 의 손끝이 왼쪽 부위만 판정
tr = DualTracker(30, rmap)
for _ in range(20): act, _d = tr.update_tips({"L": pR, "R": None})     # 오른쪽 잎 위 점을 왼쪽 손끝으로 넣어도 왼쪽 잎 부위 겹침만 봄 → 판정 없음
assert state_line(act) == "STATE,X,X", state_line(act)
# 단일 모드와 같은 진입 시점 (첫 프레임은 이전 위치가 없어 속도 조건 실패 → 프레임 9 에서 판정)
tr = DualTracker(30, rmap); got = []
for _ in range(12): act, _d = tr.update_tips({"L": pL, "R": None}); got.append(state_line(act))
assert got[8] == "STATE,X,X" and got[9] == "STATE,LE,X", got
print("dual 판정 테스트 통과")

# ---------------- POSTCARD 파싱 ----------------
OK = ["REC_START,2,1,100", "POSTCARD_BEGIN,2,1,2500,4", "EV,0,0,0", "EV,40,21,32", "EV,1500,0,32", "EV,2500,0,0", "POSTCARD_END,1,4"]
def feed_all(pc, lines):
    return [pc.feed(l, 1.0) for l in lines]
with tempfile.TemporaryDirectory() as td:
    calls = []
    pc = PostcardReceiver(td, uploader=lambda rec, path: calls.append(rec["uuid"]), wall=lambda: 1796000000)
    res = feed_all(pc, OK)
    assert isinstance(res[-1], Path) and res[-1].exists() and len(pc.saved) == 1 and not pc.rejected
    rec = json.loads(res[-1].read_text())
    assert rec["session"] == 1 and rec["duration_ms"] == 2500 and rec["event_count"] == 4 and rec["events"][1] == {"t_ms": 40, "left": 21, "right": 32}
    assert rec["rec_start"]["arduino_ms"] == 100 and calls == [rec["uuid"]] and res[-1].name.endswith(rec["uuid"] + ".json")
    # 같은 블록이 다시 오면(GET_POSTCARD) 저장하지 않음
    feed_all(pc, OK[1:]); assert len(pc.saved) == 1 and pc.duplicates == 1
    # 블록 사이에 낀 LOG 줄은 무시하고 정상 저장
    pc2 = PostcardReceiver(td + "/b"); feed_all(pc2, OK[:3] + ["LOG,5,1,2,0,0,-,0,0,0", "CAM,6,LE"] + OK[3:])
    assert len(pc2.saved) == 1
    # 세션 불일치 / 개수 불일치 / 끊긴 블록 / 이상한 코드 / 시간 역행 / 버전 → 저장 안 함
    bad_cases = {
        "세션": OK[:6] + ["POSTCARD_END,2,4"],
        "END개수": OK[:6] + ["POSTCARD_END,1,3"],
        "BEGIN개수": ["POSTCARD_BEGIN,2,1,2500,5"] + OK[2:],
        "끊김": OK[:5],
        "좌우바뀐코드": ["POSTCARD_BEGIN,2,1,2500,2", "EV,0,0,0", "EV,40,31,0", "POSTCARD_END,1,2"],
        "시간역행": ["POSTCARD_BEGIN,2,1,2500,2", "EV,100,0,0", "EV,40,21,0", "POSTCARD_END,1,2"],
        "버전1": ["POSTCARD_BEGIN,1,1,2500,1", "EV,0,0,0", "POSTCARD_END,1,1"],
        "숫자아님": ["POSTCARD_BEGIN,2,x,2500,1", "EV,0,0,0", "POSTCARD_END,1,1"],
    }
    for name, lines in bad_cases.items():
        p3 = PostcardReceiver(td + "/c_" + name); feed_all(p3, lines)
        assert not p3.saved, name
    # 끊긴 블록 뒤에 새 블록이 오면 앞은 버리고 뒤는 저장
    p4 = PostcardReceiver(td + "/d"); feed_all(p4, OK[:5] + OK[1:]); assert len(p4.saved) == 1 and len(p4.rejected) == 1
print("POSTCARD 파싱 테스트 통과")

# ---------------- tip-shift: 기본 꺼짐, 켜면 손가락 안쪽으로 이동 ----------------
bg = np.full((720, 1280, 3), (60, 140, 70), np.uint8)
fr = bg.copy(); fr[400:600, 380:420] = (140, 160, 185)           # 왼쪽 ROI 아래 경계에서 위로 뻗은 손가락 (Cr 142, Cb 114)
tf = TipFinder([bg]); t0 = tf.find(fr)
assert t0 is not None and t0[0] == "L" and tf.d == 0.0 and abs(t0[2] - 400) <= 2, t0     # d=0 이면 이동 없음
tf.d = 10.0; t1 = tf.find(fr)
assert t1[2] - t0[2] >= 8 and abs(t1[1] - t0[1]) <= 2, (t0, t1)                          # 손끝에서 진입점(아래) 쪽으로 약 10px
assert tf.find_side(fr, "R") is None                                                     # 오른쪽 ROI 에는 손 없음
print("tip-shift 테스트 통과")

# ---------------- 그림자 기준선 · 전력 로그 파싱 · min-conf 파일 ----------------
from realtime.leafscore_rt import ShadowBaseline, PowerLogger, resolve_min_conf
sb = ShadowBaseline(30, rmap, dual=False); sd = ShadowBaseline(30, rmap, dual=True); got = []; gotd = []
for _ in range(12):
    got.append(sb.update({"L": ("L", pL[0], pL[1], 500), "R": None})); gotd.append(sd.update({"L": ("L", pL[0], pL[1], 500), "R": None}))
tr0 = DualTracker(30, rmap); ref = []
for _ in range(12): a_, _d = tr0.update_tips({"L": pL, "R": None}); ref.append("|".join(decision_str(a_[x]) for x in ("L", "R")))
assert gotd == ref and got[9] == "LE" and got[8] == "X", (got, gotd, ref)      # 그림자 기준선 = 같은 규칙 (첫 프레임은 속도 조건 때문에 프레임 9 에 판정)
sb2 = ShadowBaseline(30, rmap, dual=False)
assert all(sb2.update({"L": None, "R": None}) == "X" for _ in range(10))        # 손 없으면 X
vals, tot = PowerLogger.parse_pmic(" VDD_CORE_A current(7)=2.00000000A\n 3V3_SYS_A current(2)=0.10000000A\n VDD_CORE_V volt(15)=0.90000000V\n 3V3_SYS_V volt(10)=3.30000000V\n EXT5V_V volt(24)=5.10000000V\n")
assert abs(tot - 2.13) < 1e-9 and vals["EXT5V_V"] == 5.1 and PowerLogger.parse_temp("temp=61.4'C") == 61.4
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "weights").mkdir(); (Path(td) / "min_conf.txt").write_text("0.42\n")
    assert resolve_min_conf(str(Path(td) / "weights/best.pt"), None)[0] == 0.42 and resolve_min_conf(str(Path(td) / "weights/best.pt"), 0.3)[0] == 0.3
with tempfile.TemporaryDirectory() as td2:
    assert resolve_min_conf(str(Path(td2) / "w/best.pt"), None)[0] == 0.25      # 파일이 없으면 0.25 + 경고
print("그림자 기준선·전력 파싱·min-conf 테스트 통과")
