# ACDT 보고서 재료 추출 2 (Leaf Score)

- 만든 날: 2026-12-10. 기존 파일은 읽기만 했다. 이미지·영상은 열지 않았다. 새로 계산한 것은 1절의 p04 집계뿐이다.

## 1. p04 44클립: d=0 과 d=0.06 (`outputs/day1204/choose_d_clips.csv`)

| d | 방법 (choose_d.py 29줄) | 맞은 클립 | 클립 정답률 |
|---|---|---|---|
| 0 | v2 (`--tip-shift 0`) | 32/44 | 0.727 |
| 0.06 | v3 (`--tip-shift 0.06`) | 33/44 | 0.750 |

부위·동작별 (p04):

| 클립 종류 | d=0 | d=0.06 |
|---|---|---|
| blade_hover | 3/4 | 3/4 |
| blade_touch | 9/12 | 10/12 |
| edge_touch | 7/12 | 8/12 |
| none_pass | 4/4 | 4/4 |
| vein_touch | 9/12 | 8/12 |

참고로 같은 파일의 p03 44클립: d=0 28/44, d=0.06 32/44 (88클립 합계는 choose_d.md 의 0.682 / 0.739 와 같음).

### 1.1 d=0 이 최종 평가의 v2 와 같은 방법인가 — 코드 확인

`pipeline1204/choose_d.py`

```text
  26              if a.yolo:
  27                  YOLO_OPTS["shift"] = f; dec, _, _ = run_clip(r, "yolo:" + a.yolo, f, RES / "choose_d_logs")
  28              else:
  29                  dec, _, _ = run_clip(r, "v3" if f > 0 else "v2", f, RES / "choose_d_logs")
  30              top, _ = summarize(dec, r["want"]); res[(f, r["clip"])] = int(top == r["want"])
```

`pipeline1204/eval_final.py`

```text
  46      methods = {"v2": ("v2", 0.0), "v3": ("v3", FZ["v3_d"]), "yolo": ("yolo:" + FZ["yolo"]["weights"], 0.0)}
     …
  50      for m, (spec, frac) in methods.items():
  51          for r in man:
  52              dec, ms, fps = E.run_clip(r, spec, frac, OUTD / "logs"); top, _ = E.summarize(dec, r["want"])
```

`pipeline1204/evaluate.py`

```text
  28  def run_clip(r, method, frac, logdir):
  29      """방법별로 leafscore_rt.run 에 같은 인자 경로로 넘긴다 (판정 규칙·고정값은 그대로).
  30      v2 = 기본 | v3 = --tip-shift frac | yolo:<가중치> = --tip yolo (배경차분으로 손이 있는 잎만 골라 그 잎 ROI 에만 YOLO, 박스 중심 + --tip-shift YOLO_OPTS['shift'])"""
  31      tag = method.replace(":", "-").replace("/", "_")[-30:]
  32      log = logdir / f"{tag}__{r['clip']}.csv"; logdir.mkdir(parents=True, exist_ok=True)
  33      reg = OUT / "maps" / f'{r["person"]}_{r["leaf"]}_{r["mode"]}' / "pi_empty01"
  34      argv = ["--source", str(ROOT / r["video"]), "--bg-from", str(ROOT / r["bg_video"]), "--regions", str(reg), "--log", str(log), "--stats-every", "0"]
  35      if method == "v2": argv += ["--tip-shift", "0"]
  36      elif method == "v3": argv += ["--tip-shift", str(frac)]
  37      elif method.startswith("yolo:"): argv += ["--tip", "yolo", "--weights", str(ROOT / method.split(":", 1)[1]), "--tip-shift", str(YOLO_OPTS["shift"]), "--yolo-fallback", YOLO_OPTS["fallback"]] + (["--min-conf", str(YOLO_OPTS["min_conf"])] if YOLO_OPTS["min_conf"] is not None else [])   # min_conf 를 안 주면 가중치 옆 min_conf.txt (학습 val 로 정한 값)
  38      else: raise SystemExit(f"모르는 방법 {method}")
  39      res = rt.run(rt.parse(argv), quiet=True)
  40      rows = list(csv.DictReader(open(log))); dec = [x["decision"] for x in rows]
  41      return dec, [float(x["proc_ms"]) for x in rows], res["fps"]
  42  
  43  
  44  def summarize(dec, want):
  45      on = [d for d in dec if d != "X"]
  46      top = max(set(on), key=on.count) if on else "X"
  47      return top, len(on) / max(1, len(dec))
```

- 확인 결과: 같은 방법이다. choose_d.py 는 d=0 일 때 `run_clip(r, "v2", …)`, eval_final.py 는 v2 를 `("v2", 0.0)` 로 같은 `evaluate.run_clip` 에 넘긴다. 둘 다 `--tip-shift 0` 으로 `leafscore_rt.run` 을 부르고, 클립 판정은 같은 `summarize`(X 가 아닌 판정 중 프레임 수가 가장 많은 것, 없으면 X), 정답 비교는 `top == want` 다.
- 파일 수정 시각: realtime/leafscore_rt.py 12-04 17:29:34, pipeline1204/evaluate.py 12-04 17:29:47 — d 선택 실행(12-05 11:52–12:15)과 최종 평가(12-05 12:24–12:36)보다 앞이라, 두 실행은 같은 판정 코드로 돌았다(파일 시각 기준 추정, 실행 당시 사본은 없음).
- 다른 점: 최종 평가는 p01·p02(lock·조명) 클립에만 돌았고 p04 는 평가하지 않았다. 지도·배경은 둘 다 사람별 empty 로 만든 것(`run_clip` 33–34줄).

### 1.2 choose_d_yolo.md 와 같은 44클립인가 — 클립 이름 확인

- `choose_d_yolo_clips.csv` 는 없다(outputs/day1204 에 없음). 대신 YOLO d 선택 실행이 클립마다 남긴 로그 `outputs/day1204/choose_d_logs/s_day1204_main_weights_best.pt__<클립>.csv` 의 이름으로 비교했다.
- 로그 44개의 클립 이름과 choose_d_clips.csv 의 p04 클립 44개가 **완전히 같다** (44개 일치, 빠지거나 더 있는 이름 없음). manifest 의 p04 클립 44개(제외 0개)와도 같다.
- 이 로그는 선택용 2차 모델(600장, 0.591) 실행의 것이다. 첫 모델(401장, 0.659) 실행도 같은 파일 이름(가중치 경로가 같은 `day1204_main/weights/best.pt`)으로 썼기 때문에 덮어써졌고, 첫 실행의 클립 이름은 파일로 남아 있지 않다.
- 첫 실행이 같은 44클립이라고 볼 근거(간접): prev401/choose_d_yolo.md 에 '클립 44개, 사람 [\'p04\']' 로 적혀 있고, 클립을 고르는 manifest 는 12-04 17:26:38 이후 바뀌지 않았다(첫 실행 md 12-05 11:14:26). 단, choose_d.py 는 12-05 11:53:00 에 수정돼(격자 확장·규칙 B) 첫 실행 때의 코드 사본은 없다.

| p04 44클립 | 방법 | 클립 정답률 | 출처 |
|---|---|---|---|
| d=0 | v2 (배경차분 손끝) | 0.727 (32/44) | choose_d_clips.csv |
| d=0.06 | v3 | 0.750 (33/44) | choose_d_clips.csv |
| YOLO d=0 | 첫 모델 (401장) | 0.659 | prev401/choose_d_yolo.md |
| YOLO d=0.01 | 선택용 2차 (600장) | 0.591 | choose_d_yolo.md |

- 같은 44클립에서 v2·v3 가 YOLO(두 모델 모두)보다 높았다. 이 YOLO 는 p03 만으로 학습한 day1204_main 이고, 최종 평가 모델(day1204_full)은 p04 도 학습해 p04 로는 비교할 수 없다.

## 2. `logs/analysis_log.md` 12/2–12/5: 지표 선언 승인·macro-F1→정답률·[결정 필요] 결정 기록

- 찾은 결과: **12/2–12/5 구간(192–325줄)에 해당 기록이 없다.** 다음 셋 모두 로그에 없다: (1) 지표 선언 승인, (2) macro-F1 에서 정답률로 바꾼 이유, (3) [결정 필요] 항목(이벤트 2개 이상 처리, 채점 규칙, 닿은 시점 기준)을 정한 기록.
- 검색어: macro, F1, 정답률로, 지표 선언/승인, 결정 필요, [결정, 닿은 시점, 이벤트 처리, 채점 규칙, 클립 판정, top (로그 전체). docs·outputs·pipeline1204 의 md 에서도 승인·변경 문구는 찾지 못했다.
- 아래는 관련된 원문 줄이다(결정 기록이 아님).

12/2 새벽 — 초안 작성과 '승인 필요' 표시:

`logs/analysis_log.md`

```text
 192  ## 2026-12-02 새벽 — 밤샘 작업 (혼자, 상세: outputs/overnight_2026-12-02.md)
     …
 197  - 작업 C: docs/labeling_rulebook_draft.md, metrics_declaration_draft.md, recording_plan_draft.md (초안, 결정 필요 항목 표시).
 198  - 변경 없음: 기준선 고정값·지도 v2, baseline/, realtime/leafscore_rt.py, data/raw·stress·pilot. 외부 업로드 없음, Pi 접속 없음. `.venv` 패키지 설치 시도는 거부되어 하지 않음(설치는 envs/ 에서만).
 199  - 다음: 사용자 결정 목록(overnight_2026-12-02.md) 확인 → 라벨 규칙·지표 승인 → 최종 촬영.
```

12/2 오후 — 이 시점 채점은 macro-F1 (12/4 촬영 전 데이터):

`logs/analysis_log.md`

```text
 208  ## 2026-12-02 오후 — 분석 담당 쪽: PM 요청 [1]–[6] (Claude 실행)
     …
 210    - 채점: touch 72클립(s01–s07 56, s08–09 16), 이벤트 규칙 고정값 그대로, macro-F1 4클래스, 부트스트랩 1000(seed 0).
```

12/4 — 평가 방식 기록 (지표 이름은 없음):

`logs/analysis_log.md`

```text
 249  ## 2026-12-04 — 촬영 데이터 처리 파이프라인 (`pipeline1204/`), 아직 진짜 촬영본으로는 안 돌림
     …
 251  - lock(p01·p02, 모드 lock)은 별도 버킷·별도 데이터셋(`*_lock`)으로 분리, `train.py` 가 거부, `choose_d.py` 는 train 버킷만 사용. 평가는 사람별 empty 로 만든 지도·배경으로 v2 / v3(--tip-shift) / YOLO 를 같은 `leafscore_rt.run` 경로로 채점, 클립 단위 부트스트랩 CI, 전극(`arduino_<사람>.csv`) 비교 포함.
```

지표 선언 초안의 해당 항목 (원문, 승인 전 표시 그대로):

`docs/metrics_declaration_draft.md`

```text
   1  # 지표 선언 — **초안** (2026-12-02 새벽 작성, 사람 승인 전, 확정 아님)
   2  
   3  최종 촬영 **전에** 선언하고 날짜를 남긴다. 선언 뒤에는 바꾸지 않는다 (바꾸면 변경 이유·날짜 기록). `[결정 필요]` 는 사람이 정한다.
   4  
   5  ## 1. 주 지표: 부위 판정 macro-F1
   6  - 판정 단위: 시험 클립 1개 = 판정 1개 (클립 안에서 규칙이 낸 부위 이벤트). 클래스: `edge`, `vein`, `blade`, `none`(이벤트 없음). 잎(왼/오른)이 틀리면 오답. macro-F1 = 네 클래스 F1 의 단순 평균.
   7  - 정답: 파일명 동작 (촬영자가 실제로 한 행동). touch 클립은 그 부위, hover·pass·빈 화면 클립은 `none`. 기준선·모델 출력으로 정답을 만들지 않는다. 구리 전극 기록은 검증용 (12/2 미팅에서 정답에 쓸지 결정).
   8  - 이벤트가 둘 이상 나온 클립의 처리(첫 이벤트 / 가장 긴 이벤트)를 **[결정 필요]** — 기준선 평가(`baseline/overlap_rule.py` 의 이벤트 규칙)와 같은 방식으로 맞추는 것을 제안.
   9  - 평가 규칙: 오프라인 이벤트 규칙(기준선 고정값)과 실시간 StreamRule(12/1 수정 유지 규칙 포함) 중 어느 것으로 채점할지 **[결정 필요]**. 같은 규칙을 기준선과 모델에 똑같이 적용한다.
     …
  16  | 판정 지연 | 닿은 시점 → 판정이 나온 시점(초), 중앙값·95 백분위 | '닿은 시점' 기준(전극 로그 / 사람이 표시한 프레임)을 **[결정 필요]** |
```

최종 평가 코드가 실제로 쓴 지표·클립 판정 (코드 docstring, 결정 기록은 아님):

`pipeline1204/eval_final.py`

```text
   5  정답:
   6    (1) 부위 정답 (클립 단위) = 파일명의 동작 (사람이 실제로 한 행동, CLAUDE.md 정답 규칙). touch → 그 잎·부위, hover·pass → X.
   7        클립 판정 = 클립에서 X 가 아닌 판정 중 프레임 수가 가장 많은 것 (없으면 X).
   8    (2) 손끝 위치 정답 (프레임 단위) = merge-lock 결과 = labelerA+labelerB이 초안 없이 그린 손톱 박스 (data/processed/fingertip/<NAME>_lock/labels_all).
   9        라벨된 프레임에서 각 방법의 손끝이 사람 손톱 박스 안에 있는지, 박스 중심까지 거리, 손 없는 프레임의 오검출.
  10  지표: 부위 정답률(전체, 좌우·부위별), 혼동표(정답 × 판정, 특히 E→B·V→B), 95% 구간(클립 단위 부트스트랩 2000회, seed 0), 방법 간 짝지은 차이.
```

- 정리(사실): 초안은 macro-F1(클래스 edge·vein·blade·none)을 주 지표로 적었고, 최종 평가 report.md 는 클립 부위 정답률(top == 정답, 클래스 LE·LV·LB·RE·RV·RB·X)을 냈다. 둘 사이의 변경 이유·날짜는 로그에 없다. 결정이 다른 곳(대화·회의·메신저)에 있었다면 출처를 직접 확인해야 한다.

## 3. `outputs/day1204/FROZEN_eval_config.json` 의 지표·채점 규칙·클립 판정·잠금 사람

- 이 파일에는 지표, 채점 규칙, 클립 판정 방식, 잠금 사람 목록을 위한 **별도 항목이 없다.** 최상위 키: `frozen_at`, `v3_d`, `yolo`, `baseline`, `map_options`, `manifest_sha256`, `exclude_clips_sha256`, `lock_labels_sha256`, `lock_labels_n`, `selection_evidence`, `rule`.
- 가장 가까운 항목은 `rule` 문자열 하나다(원문):

```json
"rule": "선택은 train(p03·p04) 데이터로만, 이 파일 이후 재선택 금지. 평가 세트: lock(p01·p02), bright, dark."
```

- 함께 고정된 판정 고정값 `baseline.BASELINE`: {"theta": 0.3, "T": 0.1, "k": 0.1, "entry_s": 0.2, "vmax_frac": 0.012}, `RELEASE_FRAMES` 5. 해시로 고정된 것: manifest, exclude_clips, lock 라벨(754장).
- `eval_final/FROZEN_eval_config.json` 은 이 파일과 바이트 단위로 같다.
- 실제 정의가 있는 곳 (설정 파일이 아니라 코드):

| 항목 | 위치 | 내용 |
|---|---|---|
| 지표 | `pipeline1204/eval_final.py:5-10` (docstring), report.md 1절 제목 | 클립 부위 정답률 (top == 정답) |
| 채점 규칙 | `pipeline1204/evaluate.py:28-41` | `leafscore_rt.run` (실시간 StreamRule 경로), 고정값 그대로 |
| 클립 판정 | `pipeline1204/evaluate.py:44-47` `summarize` | X 가 아닌 판정 중 프레임 수가 가장 많은 것, 없으면 X |
| 잠금 사람 | `pipeline1204/common.py:15` | `LOCK_PERSONS = ("p01", "p02")` |

`pipeline1204/common.py`

```text
  15  LOCK_PERSONS = ("p01", "p02")
```

## 4. `outputs/day1204/eval_final/` 안 파일 (이름만)

```text
FROZEN_eval_config.json
clip_results.csv
logs/
report.md
tip_frames.csv
```

- `logs/` 안: CSV 333개 = 클립별 프레임 로그 (`s_day1204_full_weights_best.pt__<클립>.csv` 111개, `v2__<클립>.csv` 111개, `v3__<클립>.csv` 111개).
- 이미지·영상 파일: 0개. 오판 사례 목록 파일(이름에 error·오판·fail·mistake 등)도 없다.
- 오판을 뽑을 수 있는 자료는 있다: `clip_results.csv` 의 `ok=0` 행(클립 단위), report.md 4절 혼동표, `tip_frames.csv`(프레임 단위 손끝 inside·dist). 지표 선언 초안의 '오판 사례 10–20개 이미지'는 아직 만들어지지 않았다.
