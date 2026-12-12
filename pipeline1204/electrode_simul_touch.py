"""전극 동시 터치 분석 (12/4 현장 시험 data/raw_1204/elec_*.csv, UNO 코드 arduino/uno_test_1204/LeafScore_Touch_StopFix.ino). 원본은 읽기만 한다.
조건: 1_none(손 뗌) / 2a_A0only / 2b_A1only / 3_A0first(A0 먼저→양쪽) / 4_A1first(A1 먼저→양쪽).
분석에서 뺀 것: (a) 'SOUND TEST' 부팅 점검 구간(Pi 가 포트를 열면 UNO 가 재부팅돼 A 2초·B 2초·동시 3초 점검, 센서 꺼짐) 줄, (b) 재부팅 직전 버퍼에 남아 있다가 한꺼번에(1ms 간격) 들어온 이전 실행의 센서 줄(TOUCH MODE 줄 이전의 센서 줄 전부), (c) TOUCH MODE 첫 샘플(센서 안정 전·터치 상승 중인 값).
구간 나누기(3·4번): 구간 경계는 별도 사람 기록이 아니라 raw 값의 큰 계단(수백 count)으로 잡았다. 계단 한 샘플(0.5초 간격이라 전환 중 값)은 '전환' 으로 따로 둔다.
사용: .venv/bin/python pipeline1204/electrode_simul_touch.py → outputs/day1204/electrode_simul_touch.md"""
import csv, re, sys
from pathlib import Path
import numpy as np
from common import *

EL = re.compile(r"^A0=(-?\d+) touch=(\d) fault=(\d) audio_cmd=(\d)\s+A1=(-?\d+) touch=(\d) fault=(\d) audio_cmd=(\d)$")
FILES = ["elec_1_none", "elec_2a_A0only", "elec_2b_A1only", "elec_3_A0first", "elec_4_A1first"]
CUR = dict(ON=(1100, 1100), OFF=(1050, 800))            # ino: ON[2]={1100,1100}, OFF[2]={1050,800}
ON_MS, OFF_MS = 60, 120


def load(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig"))); phase = "pre"; S = []; n_sound = 0; boot_t = []; stale = 0
    for r in rows:
        l = r["line"].strip(); t = float(r["pi_epoch_s"])
        if "SOUND TEST" in l: n_sound += 1; boot_t.append(t)
        if "LEAFSCORE TOUCH STOPFIX" in l or "SOUND TEST" in l: phase = "boot"
        if "TOUCH MODE" in l: phase = "touch"
        m = EL.match(l)
        if m:
            if phase == "touch": S.append(dict(t=t, a0=int(m[1]), t0=int(m[2]), f0=int(m[3]), c0=int(m[4]), a1=int(m[5]), t1=int(m[6]), f1=int(m[7]), c1=int(m[8])))
            else: stale += 1
    return dict(rows=len(rows), S=S, n_sound=n_sound, boot_s=(max(boot_t) - min(boot_t)) if boot_t else 0.0, stale=stale)


def segments(name, S):
    """각 샘플에 조건 라벨. 첫 샘플은 'start' (분석 제외)."""
    lab = ["start"] + [None] * (len(S) - 1); a0 = [s["a0"] for s in S]; a1 = [s["a1"] for s in S]; n = len(S)
    if name == "elec_1_none": lab[1:] = ["none"] * (n - 1)
    elif name == "elec_2a_A0only":
        end = next(i for i in range(1, n) if a0[i] < 1100)
        lab[1:end] = ["A0만"] * (end - 1); lab[end:] = ["뗌"] * (n - end)
    elif name == "elec_2b_A1only":
        end = next(i for i in range(1, n) if a1[i] < 800)
        lab[1:end] = ["A1만"] * (end - 1); lab[end:] = ["뗌"] * (n - end)
    elif name == "elec_3_A0first":
        b = next(i for i in range(1, n) if a1[i] > 700)                       # 계단 시작 샘플(전환)
        e = next(i for i in range(b, n) if a0[i] < 1030 and a1[i] < 700)
        lab[1:b] = ["A0만"] * (b - 1); lab[b] = "전환"; lab[b + 1:e] = ["양쪽"] * (e - b - 1); lab[e:] = ["뗌"] * (n - e)
    elif name == "elec_4_A1first":
        b = next(i for i in range(1, n) if a0[i] > 1050)
        e = next(i for i in range(b, n) if a0[i] < 1030 and a1[i] < 700)
        lab[1:b] = ["A1만"] * (b - 1); lab[b:e] = ["양쪽"] * (e - b); lab[e:] = ["뗌"] * (n - e)
    return lab


def simulate(S, ON, OFF):
    """코드의 Gate.update 를 샘플 단위로 재현. 샘플 간격 0.5초 ≫ ON_MS 60 / OFF_MS 120 이라 지연은 무시하고 히스테리시스만 본다. 시작은 꺼짐(resetGates)."""
    st = [False, False]; out = []
    for s in S:
        raw = (s["a0"], s["a1"])
        for i in range(2): st[i] = (raw[i] > OFF[i]) if st[i] else (raw[i] >= ON[i])
        out.append((int(st[0]), int(st[1])))
    return out


def stat(v):
    v = np.asarray(v); return f"{v.min():d} / {int(np.median(v))} / {v.max():d}" if len(v) else "–"


def main():
    D = {f: load(RAW / f"{f}.csv") for f in FILES}; order = []; table = {}
    for f in FILES:
        S = D[f]["S"]; lab = segments(f, S); D[f]["lab"] = lab
        for s, l in zip(S, lab):
            s["cond"] = l
            if l not in ("start", "전환"): table.setdefault((f, l), []).append(s)
    L = ["# 전극 동시 터치 분석 (12/4 현장 시험)", "", "원본(`data/raw_1204/elec_*.csv`)은 수정하지 않았고, 이 문서는 `pipeline1204/electrode_simul_touch.py` 가 만든다.", "",
         "- A0 = 오른쪽 하트 잎, A1 = 왼쪽 길쭉한 잎 (12/4 배선). 두 센서는 **같은 송신핀 D7 을 공유**한다 (`CapacitiveSensor(7,A0)`, `(7,A1)`).",
         "- 기준값 (ino): `ON={1100,1100}`, `OFF={1050,800}` (A0 ON 1100/OFF 1050, A1 ON 1100/OFF 800), 켜짐 60ms·꺼짐 120ms 지속.", "",
         "## 0. 분석에서 뺀 것", "", "| 파일 | 전체 줄 | `SOUND TEST` 줄 (부팅 점검, 센서 꺼짐) | 부팅 점검 시간(초) | 재부팅 직전 버퍼의 이전 실행 센서 줄 | 분석한 TOUCH MODE 센서 샘플 | 첫 샘플(제외) |", "|---|---|---|---|---|---|---|"]
    for f in FILES:
        d = D[f]; L.append(f"| {f} | {d['rows']} | {d['n_sound']} | {d['boot_s']:.1f} | {d['stale']} | {len(d['S'])} | A0={d['S'][0]['a0']}, A1={d['S'][0]['a1']} |")
    L += ["", "TOUCH MODE 줄 이후의 센서 줄만 썼다. 샘플 간격은 약 0.5초(파일당 25–36개)라 **조건마다 샘플이 적다** — 최솟값·최댓값은 그 샘플 안에서의 값이다.", "",
          "## 1. 조건별 raw 값 (최소 / 중앙 / 최대)와 touch=1 비율", "", "touch=1 비율은 UNO 가 실제로 기록한 `touch=` 값 (현재 기준값으로 UNO 가 판정한 결과).", "",
          "| 파일 | 구간 | n | A0 raw | A0 touch=1 | A1 raw | A1 touch=1 |", "|---|---|---|---|---|---|---|"]
    for (f, l), ss in table.items():
        L.append(f"| {f} | {l} | {len(ss)} | {stat([s['a0'] for s in ss])} | {np.mean([s['t0'] for s in ss]):.2f} | {stat([s['a1'] for s in ss])} | {np.mean([s['t1'] for s in ss]):.2f} |")
    # 요약 분포
    def pool(name, labs, key): return [s[key] for (f, l), ss in table.items() if (f, l) in labs for s in ss]
    rest = [(f, "none") for f in FILES[:1]] + [(f, "뗌") for f in FILES[1:]]
    P = dict(
        rest0=pool("r", rest, "a0"), rest1=pool("r", rest, "a1"),
        a0_alone=pool("x", [("elec_2a_A0only", "A0만"), ("elec_3_A0first", "A0만")], "a0"), a1_alone=pool("x", [("elec_2b_A1only", "A1만"), ("elec_4_A1first", "A1만")], "a1"),
        a0_when_a1_alone=pool("x", [("elec_2b_A1only", "A1만"), ("elec_4_A1first", "A1만")], "a0"), a1_when_a0_alone=pool("x", [("elec_2a_A0only", "A0만"), ("elec_3_A0first", "A0만")], "a1"),
        a0_both_first=pool("x", [("elec_3_A0first", "양쪽")], "a0"), a1_both_late=pool("x", [("elec_3_A0first", "양쪽")], "a1"),
        a1_both_first=pool("x", [("elec_4_A1first", "양쪽")], "a1"), a0_both_late=pool("x", [("elec_4_A1first", "양쪽")], "a0"))
    L += ["", "### 요약 분포 (센서별, 상황별 raw 최소 / 중앙 / 최대, n)", "", "| 센서 | 상황 | raw | n |", "|---|---|---|---|",
          f"| A0 | 손 뗌 (1·2·3·4 의 뗌 구간) | {stat(P['rest0'])} | {len(P['rest0'])} |", f"| A0 | A0 만 누름 | {stat(P['a0_alone'])} | {len(P['a0_alone'])} |", f"| A0 | A1 만 누름 (A0 는 안 누름) | {stat(P['a0_when_a1_alone'])} | {len(P['a0_when_a1_alone'])} |",
          f"| A0 | 양쪽 — A0 가 먼저 | {stat(P['a0_both_first'])} | {len(P['a0_both_first'])} |", f"| A0 | 양쪽 — A0 가 나중 | {stat(P['a0_both_late'])} | {len(P['a0_both_late'])} |",
          f"| A1 | 손 뗌 | {stat(P['rest1'])} | {len(P['rest1'])} |", f"| A1 | A1 만 누름 | {stat(P['a1_alone'])} | {len(P['a1_alone'])} |", f"| A1 | A0 만 누름 (A1 는 안 누름) | {stat(P['a1_when_a0_alone'])} | {len(P['a1_when_a0_alone'])} |",
          f"| A1 | 양쪽 — A1 이 먼저 | {stat(P['a1_both_first'])} | {len(P['a1_both_first'])} |", f"| A1 | 양쪽 — A1 이 나중 | {stat(P['a1_both_late'])} | {len(P['a1_both_late'])} |"]
    # 2) 판정
    later0 = P["a0_both_late"]; later1 = P["a1_both_late"]
    mism = 0; tot = 0; mlist = []
    for f in FILES:
        sim = simulate(D[f]["S"], CUR["ON"], CUR["OFF"])
        for i, (s, (g0, g1)) in enumerate(zip(D[f]["S"], sim)):
            tot += 2; mism += (g0 != s["t0"]) + (g1 != s["t1"])
            if (g0, g1) != (s["t0"], s["t1"]): mlist.append(f"{f} #{i} 구간={s['cond']} raw A0={s['a0']} A1={s['a1']} 기록 touch=({s['t0']},{s['t1']}) 재현=({g0},{g1})")
    audio_eq = sum((s["c0"] == s["t0"]) + (s["c1"] == s["t1"]) for f in FILES for s in D[f]["S"]); n_all = 2 * sum(len(D[f]["S"]) for f in FILES)
    L += ["", "## 2. 나중에 누른 쪽이 touch=1 이 됐나? — 센서 문제인가 코드 문제인가", "",
          f"- **나중에 누른 쪽은 touch=1 이 한 번도 안 됐다.** 3번(A0 먼저)의 A1: 양쪽 구간 raw {stat(later1)}, touch=1 비율 {np.mean([s['t1'] for s in table[('elec_3_A0first','양쪽')]]):.2f}. 4번(A1 먼저)의 A0: raw {stat(later0)}, touch=1 비율 {np.mean([s['t0'] for s in table[('elec_4_A1first','양쪽')]]):.2f}.",
          f"- 나중에 누른 쪽의 최대 raw: A1 {max(later1)} (ON 1100 보다 {1100 - max(later1)} 낮음), A0 {max(later0)} (ON 1100 보다 {1100 - max(later0)} 낮음). **값이 ON 문턱을 못 넘었다.**",
          f"- 먼저 누른 쪽은 양쪽 구간에서 raw 가 크게 떨어졌지만(A0 단독 {int(np.median(P['a0_alone']))} → 양쪽 {int(np.median(P['a0_both_first']))}, A1 단독 {int(np.median(P['a1_alone']))} → 양쪽 {int(np.median(P['a1_both_first']))}) OFF 문턱(A0 1050, A1 800) 위라서 touch=1 이 **유지**됐다 (A0 최소 {min(P['a0_both_first'])}, A1 최소 {min(P['a1_both_first'])}). 그래서 \"먼저 누른 쪽만 울린다\".",
          f"- 코드 확인: ino 의 `Gate.update` 를 같은 기준값으로 샘플 단위 재현한 결과가 UNO 가 기록한 touch= 값과 {tot - mism}/{tot} 일치 (어긋난 {mism}개는 모두 분석에서 뺀 TOUCH MODE 첫 샘플 — 실제 코드는 켜짐 60ms 지연 때문에 아직 0이고 샘플 단위 재현은 지연을 넣지 않아 1로 나옴: {'; '.join(mlist)}). 두 게이트는 서로 상태를 읽지 않고(\"A never clears B\") `setAudio(i, gate[i].on)` 도 채널별이다. `audio_cmd` 는 touch 와 {audio_eq}/{n_all} 일치(touch=1 이면 재생 명령이 나가고 0 이면 안 나감). 즉 **나중에 누른 쪽의 소리 명령이 안 나간 이유는 touch=0 이기 때문**이고, 코드가 막은 것이 아니다.",
          "- **판정: 센서(측정값) 문제.** 두 전극을 동시에 누르면 두 채널 raw 가 모두 비슷한 값(약 1030–1110)으로 수렴해 단독 터치 때보다 낮아지고, 나중에 누른 쪽은 현재 ON(1100) 아래에 머문다. 코드 로직 버그는 이 데이터에서 보이지 않는다.",
          "- 한계: ① 나중에 누른 쪽이 touch=1 이 된 샘플이 없어서, 그 경우 두 번째 DFPlayer 가 실제로 재생되는지(오디오 경로)는 이 데이터로 확인하지 못했다 (2a·2b 단독 터치에서는 audio_cmd=1). ② 두 채널이 왜 같이 내려가는지 원인 메커니즘은 확인 못 함 — 공유 송신핀 D7 과 손이 두 판을 이어 주는 것이 의심되는 가설일 뿐이다.", ""]
    # 3) 현재 기준값 판정 표
    L += ["## 3. 현재 기준값(A0 ON 1100/OFF 1050, A1 ON 1100/OFF 800)에서 조건별 판정", "", "UNO 기록(touch=) 기준. 기대 = 사람이 실제로 누른 쪽.", "", "| 조건 | 구간 | 기대 | A0 touch=1 | A1 touch=1 | 판정 |", "|---|---|---|---|---|---|"]
    exp = {"none": (0, 0), "뗌": (0, 0), "A0만": (1, 0), "A1만": (0, 1), "양쪽": (1, 1)}
    for (f, l), ss in table.items():
        m0, m1 = np.mean([s["t0"] for s in ss]), np.mean([s["t1"] for s in ss]); e = exp[l]; ok = (round(m0) == e[0]) and (round(m1) == e[1])
        L.append(f"| {f} | {l} | A0={e[0]} A1={e[1]} | {m0:.2f} | {m1:.2f} | {'맞음' if ok else '**틀림**' + (' — 나중에 누른 쪽 놓침' if l == '양쪽' else '')} |")
    # 4) 추천
    r0, r1 = max(P["rest0"]), max(P["rest1"]); l0 = min(P["a0_both_late"] + P["a0_both_first"]); l1 = min(P["a1_both_late"] + P["a1_both_first"])
    oth0 = max(P["a0_when_a1_alone"]); oth1 = max(P["a1_when_a0_alone"])
    REC = dict(ON=(1060, 800), OFF=(1040, 700))
    L += ["", "## 4. 추천 ON/OFF (이 데이터에서 동시 터치는 잡고, 손 뗐을 때는 안 잡는 값)", "",
          f"- A0 가 움직일 수 있는 범위: 손 뗌 최대 {r0}, 상대 센서만 눌렀을 때 최대 {oth0}, 양쪽 누를 때 최소 {l0}. 즉 **ON 은 {max(r0, oth0)} 보다 크고 {l0} 보다 작아야** 하고 간격이 {l0 - max(r0, oth0)} count 뿐이다 (손 뗌 raw 의 흔들림은 약 ±{(max(P['rest0']) - min(P['rest0'])) // 2}).",
          f"- A1: 손 뗌 최대 {r1}, 상대 센서만 눌렀을 때 최대 {oth1}, 양쪽 누를 때 최소 {l1} → 여유가 크다 ({l1 - max(r1, oth1)} count).", "",
          "| 센서 | 현재 ON/OFF | **추천 ON/OFF** | ON−OFF 간격 | OFF − 손 뗌 최대 | ON − 손 뗌 최대 | 양쪽 최소 − ON |", "|---|---|---|---|---|---|---|",
          f"| A0 | {CUR['ON'][0]}/{CUR['OFF'][0]} | **{REC['ON'][0]}/{REC['OFF'][0]}** | {REC['ON'][0] - REC['OFF'][0]} | {REC['OFF'][0] - max(r0, oth0)} | {REC['ON'][0] - max(r0, oth0)} | {l0 - REC['ON'][0]} |",
          f"| A1 | {CUR['ON'][1]}/{CUR['OFF'][1]} | **{REC['ON'][1]}/{REC['OFF'][1]}** | {REC['ON'][1] - REC['OFF'][1]} | {REC['OFF'][1] - max(r1, oth1)} | {REC['ON'][1] - max(r1, oth1)} | {l1 - REC['ON'][1]} |", ""]
    # 추천값 시뮬레이션
    L += ["### 추천값으로 5개 파일을 다시 판정 (히스테리시스 샘플 단위 재현)", "", "| 조건 | 구간 | 기대 | A0 touch=1 | A1 touch=1 | 판정 |", "|---|---|---|---|---|---|"]
    bad = 0
    simrec = {f: simulate(D[f]["S"], REC["ON"], REC["OFF"]) for f in FILES}
    for (f, l), ss in table.items():
        idx = [i for i, s in enumerate(D[f]["S"]) if s["cond"] == l]; g = np.array([simrec[f][i] for i in idx]); m0, m1 = g[:, 0].mean(), g[:, 1].mean(); e = exp[l]; ok = (round(m0) == e[0]) and (round(m1) == e[1]); bad += (not ok)
        L.append(f"| {f} | {l} | A0={e[0]} A1={e[1]} | {m0:.2f} | {m1:.2f} | {'맞음' if ok else '**틀림**'} |")
    L += ["", f"틀린 구간 {bad}개.", ""]
    # p01 영상 클립 구간 (hover·pass 오검출 여부)
    p01 = RAW / "arduino_p01.csv"
    if p01.exists() and (OUT / "manifest.csv").exists():
        EP = re.compile(r"A0=(-?\d+) touch=(\d) fault=(\d).*?A1=(-?\d+) touch=(\d) fault=(\d)"); ts = []; v0 = []; v1 = []
        for r in csv.DictReader(open(p01, encoding="utf-8-sig")):
            m = EP.search(r["line"])
            if m and m[3] == "0" and m[6] == "0": ts.append(float(r["pi_epoch_s"])); v0.append(int(m[1])); v1.append(int(m[4]))
        ts, v0, v1 = np.array(ts), np.array(v0), np.array(v1)
        L += ["### 참고: p01 촬영(lock) 클립 구간의 raw (같은 센서, 시험용 스케치로 기록, 영상 시작~t_end)", "",
              "손이 잎에 닿지 않는 클립(hover·pass)에서 추천 ON 을 넘는 샘플이 있는지, 닿는 클립에서 추천 ON 을 넘는지. A0 추천값은 현장 시험(위 1–4)에서 먼저 범위를 잡고, 이 구간으로 A0 위쪽 여유만 점검해 조정했다.", "",
              "| 구간 | 클립 수 | 샘플 수 | A0 raw 최소/중앙/최대 | A1 raw 최소/중앙/최대 | A0 ≥ 추천 ON 샘플 | A1 ≥ 추천 ON 샘플 |", "|---|---|---|---|---|---|---|"]
        groups = {}
        for r in load_manifest():
            a, b = float(r["cam_start_epoch"]), float(r["end_epoch"]); mk = (ts >= a) & (ts <= b)
            key = "hover·pass (닿지 않음)" if r["action"] != "touch" else ("touch — 오른쪽 잎 (A0 를 눌러야 함)" if r["side"] == "R" else "touch — 왼쪽 잎 (A1 을 눌러야 함)")
            g = groups.setdefault(key, dict(n=0, a0=[], a1=[])); g["n"] += 1; g["a0"] += list(v0[mk]); g["a1"] += list(v1[mk])
        for k, g in groups.items():
            a0, a1 = np.array(g["a0"]), np.array(g["a1"])
            if "왼쪽" in k: a0_when_left_touch = a0.max()
            L.append(f"| {k} | {g['n']} | {len(a0)} | {stat(a0)} | {stat(a1)} | {(a0 >= REC['ON'][0]).sum()} | {(a1 >= REC['ON'][1]).sum()} |")
        L.append("")
        l_a0 = a0_when_left_touch
        L += [f"- **A0 쪽 여유가 좁다는 증거**: p01 왼쪽 잎(A1)을 누르는 클립에서 **A0 가 최대 {l_a0}** 까지 올라간다 (현장 시험 2b·4 의 A0 최대 {oth0} 보다 높음 — A1 을 누를 때 A0 에 새는 정도가 상황마다 다름). 이 때문에 A0 추천을 ON {REC['ON'][0]}/OFF {REC['OFF'][0]} 로 잡았다 (여유: 상대 센서 터치 중 A0 최대 {l_a0} 까지 {REC['ON'][0] - l_a0}, 양쪽 최소 {l0} 까지 {l0 - REC['ON'][0]}, 현장 시험 손 뗌 최대 {max(r0, oth0)} 와 OFF 여유 {REC['OFF'][0] - max(r0, oth0)}, ON−OFF 20).",
              f"- 더 예민한 대안 A0 ON/OFF = 1050/1030: 나중에 누른 쪽을 더 확실히 잡지만 p01 의 A0 최대 {l_a0} 까지 여유가 {1050 - l_a0} count 뿐이라 오검출 위험이 큼. 어느 쪽이든 **A0 는 위아래 여유가 15–35 count 수준**이라 값만으로는 불안정할 수 있다. (p01 은 lock 영상 세트의 전극 기록이라 **이 값을 보고 카메라 쪽 어떤 선택도 하지 않았다**; 전극 문턱의 참고로만 썼다.)", ""]
    # 5) 하드웨어
    L += ["## 5. 값만으로 불안하면 — 하드웨어·코드 제안 (모두 시험해 보지 않은 제안, 효과는 확인 못 함)", "",
          "값으로 되는 폭이 A0 에서 좁다(위 4번: 손 뗌 최대와 양쪽 최소 사이 수십 count). 잎·손·케이블 상태가 바뀌면 기준선이 움직일 수 있으므로 현장에서 다시 값을 읽어 봐야 한다.", "",
          "1. **송신핀 분리**: 센서마다 송신핀을 따로 쓴다 (`CapacitiveSensor(7,A0)`, `CapacitiveSensor(12,A1)` 처럼). 지금은 D7 하나를 두 센서가 공유한다. 효과는 가설(두 채널이 같이 내려가는 원인이 공유 송신 경로라면 줄어듦) — 손이 두 판을 이어 주는 효과는 남을 수 있다.",
          "2. **측정 중 다른 채널 접지**: 코드만으로 가능. A0 를 읽는 동안 A1 핀을 `OUTPUT LOW` 로 두었다가 끝나면 `INPUT` 으로 돌리고, A1 을 읽을 때는 반대로. 손이 이어 주는 경로로 한 채널이 다른 채널 쪽으로 새는 것을 줄이는 방법.",
          "3. **전극과 GND 사이 작은 콘덴서 / 저항 조정**: 수신핀과 GND 사이에 작은 콘덴서(값은 시험으로 정해야 함, 확인 못 함)를 달면 노이즈와 서로 간섭이 줄 수 있지만 단독 터치 감도도 같이 줄어든다. 송신 저항을 키우면 감도가 올라가므로 raw 폭(손 뗌 대비 변화)이 커지는지 현장에서 비교.",
          "4. **전용 정전식 터치 IC (예: MPR121)**: 전극마다 독립 측정하고 전극별 터치/해제 문턱을 따로 조정할 수 있어 동시 터치에 강한 쪽. 이 프로젝트 지침(device/)에도 MPR121 이 후보로 적혀 있다. 배선·라이브러리 변경이 필요하다.",
          "5. **카메라 판정을 주 경로로 쓰기**: 전극은 이미 fail-safe 이므로, 양쪽 동시 터치가 필요한 장면은 `--dual`(잎별 따로 판정) 카메라 쪽에서 해결하고 전극은 한쪽만 믿는다.", ""]
    RES.mkdir(parents=True, exist_ok=True); (RES / "electrode_simul_touch.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
