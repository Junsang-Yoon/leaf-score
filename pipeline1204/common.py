"""12/4 촬영 데이터 처리 파이프라인 공통 (이름 규칙, 경로, 분류).

클립 이름: {사람}_{잎}_{모드}_{L|R}_{edge|vein|blade|none}_{touch|hover|pass}_{번호}.mp4
빈 화면:   {사람}_{잎}_{모드}_empty.mp4          (사람·잎·모드에는 밑줄 `_` 를 넣지 말 것)
모드: lock(시험용, p01·p02) / train / bright / dark / newleaf
정답: touch → 그 잎·그 부위 (예 L,edge → 'LE'), hover·pass → 판정 없음 ('X').  정답의 출처는 파일명(촬영자가 한 행동).
lock 분리: LOCK_PERSONS 의 모든 클립, 또는 모드가 lock 인 모든 클립 → 'lock' 버킷. lock 은 학습·d 선택·모델 선택에 쓰지 않는다 (코드에서 거부).
"""
import csv, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "realtime")]

LOCK_PERSONS = ("p01", "p02")
MODES = ("lock", "train", "bright", "dark", "newleaf")
SIDES = ("L", "R"); REGIONS = ("edge", "vein", "blade", "none"); ACTIONS = ("touch", "hover", "pass")
CODE = {"edge": "E", "vein": "V", "blade": "B"}
NAME = os.environ.get("DAY1204_NAME", "day1204")     # 시험용으로 다른 폴더를 쓰려면 DAY1204_NAME=day1204_rehearsal DAY1204_RAW=data/raw_1204_rehearsal
RAW = ROOT / os.environ.get("DAY1204_RAW", "data/raw_1204")
OUT = ROOT / "data/processed" / NAME           # 가공물 (원본은 읽기만)
RES = ROOT / "outputs" / NAME                  # 표·그림·보고


def parse_name(stem):
    """반환 dict(kind='empty'|'clip', ...) 또는 (None, 이유)."""
    t = stem.split("_")
    if len(t) == 4 and t[3] == "empty":
        if t[2] not in MODES: return None, f"모드 '{t[2]}' 가 {MODES} 에 없음"
        return dict(kind="empty", person=t[0], leaf=t[1], mode=t[2]), None
    if len(t) == 7:
        person, leaf, mode, side, region, action, idx = t
        if mode not in MODES: return None, f"모드 '{mode}' 가 {MODES} 에 없음"
        if side not in SIDES: return None, f"잎 방향 '{side}' (L|R 아님)"
        if region not in REGIONS: return None, f"부위 '{region}' 이상"
        if action not in ACTIONS: return None, f"동작 '{action}' 이상"
        if action == "touch" and region == "none": return None, "touch 인데 부위가 none"
        if not idx.isdigit(): return None, f"번호 '{idx}' 숫자 아님"
        return dict(kind="clip", person=person, leaf=leaf, mode=mode, side=side, region=region, action=action, idx=idx), None
    return None, f"이름 조각이 {len(t)}개 (클립 7개, empty 4개여야 함)"


def want_code(d):
    """정답 판정 문자: touch 는 'LE' 같은 값, 나머지는 'X'."""
    return d["side"] + CODE[d["region"]] if d["action"] == "touch" else "X"


def bucket(d):
    """lock = 시험용(p01·p02 의 lock 모드), light = 조명 세트(bright/dark, p01·p02 가 찍어도 light), train = 학습용, newleaf. lock·light·newleaf 는 학습에 쓰지 않는다."""
    if d["mode"] in ("bright", "dark"): return "light"
    if d["person"] in LOCK_PERSONS or d["mode"] == "lock": return "lock"
    return {"train": "train", "newleaf": "newleaf"}[d["mode"]]

TEST_BUCKETS = ("lock", "light", "newleaf")   # 시험용: 학습·d 선택·모델 선택 금지


def load_manifest(path=None):
    p = Path(path) if path else OUT / "manifest.csv"
    return list(csv.DictReader(open(p)))


def rel(p):
    p = Path(p)
    try: return str(p.absolute().relative_to(ROOT))      # 심볼릭 링크를 따라가지 않음 (리허설 링크 이름 유지)
    except ValueError: return str(p)
