"""[2] Pi 5 에서 YOLO 손끝 모델 속도 측정 (학습 전 가중치, 잎 주변 ROI 만 잘라 320px 입력).

무엇을 재나
- 가중치: 학습 전 공개 가중치 yolo11n.pt (COCO). 1클래스로 다시 학습해도 본체 크기는 같아서 속도는 거의 같다 (머리 출력 수만 다름).
- 입력: leafscore_rt.py 의 ROI (L 320x450, R 340x450) 를 잘라 imgsz=320 으로 넣는다. 1280x720 전체는 넣지 않는다.
- 시간: 잘라내기 + 추론 + 후처리(NMS) 까지, 프레임마다 perf_counter 로 잰다. 앞 20 프레임은 워밍업으로 버린다.
- 두 가지를 따로 보고: (a) ROI 1개 = 손이 있는 잎만 돌릴 때, (b) ROI 2개 = 매 프레임 양쪽 잎 다 돌릴 때.
- 기준선(배경차분) 처리 평균 약 17 ms 와 합쳐 33 ms(30 fps) 안인지가 판단 기준.

사용 (Pi 에서):
  pip install ultralytics ncnn            # 처음 한 번 (NCNN 변환에 필요)
  python realtime/bench_yolo_pi.py --source pi --format ncnn            # 권장: 카메라 실시간 300 프레임
  python realtime/bench_yolo_pi.py --source pi --format pt              # 비교용: PyTorch CPU
  python realtime/bench_yolo_pi.py --source <영상.mp4> --format ncnn    # 카메라 없이 녹화 영상으로
결과: outputs/bench_yolo/<format>_<host>.csv (프레임별 ms) + 화면에 평균·95% 표.
모델 파일이 없으면 ultralytics 가 yolo11n.pt 를 내려받는다 (인터넷 필요, 영상은 어디에도 올리지 않음).
"""
import argparse, csv, platform, sys, time
from pathlib import Path
import numpy as np, cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "realtime"))
ROI = {"L": (240, 150, 560, 600), "R": (820, 170, 1160, 620)}   # leafscore_rt.py 와 같은 값


def load_model(fmt, imgsz, weights="yolo11n.pt"):
    from ultralytics import YOLO, settings
    settings.update({"sync": False})                       # 외부 전송 끔
    base = YOLO(weights)                                   # 기본: 학습 전 가중치 yolo11n.pt, --weights 로 학습한 best.pt 지정 가능
    if fmt == "pt":
        return base
    out = Path(base.export(format=fmt, imgsz=imgsz, verbose=False))   # yolo11n_ncnn_model/ 또는 yolo11n.onnx
    return YOLO(str(out), task="detect")


def frames(source, n, skip):
    if source == "pi":
        from leafscore_rt import PiSource
        src = PiSource()
        try:
            for _ in range(n + skip):
                yield src.read()
        finally:
            src.close()
    else:
        cap = cv2.VideoCapture(source); got = 0
        while got < n + skip:
            ok, im = cap.read()
            if not ok:                                     # 영상이 짧으면 처음부터 다시
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0); ok, im = cap.read()
                if not ok: break
            if im.shape[:2] != (720, 1280): im = cv2.resize(im, (1280, 720))
            yield im; got += 1
        cap.release()


def stats(a):
    a = np.asarray(a); return dict(n=len(a), mean=a.mean(), p50=np.percentile(a, 50), p95=np.percentile(a, 95), max=a.max())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="pi", help="'pi' (카메라) 또는 영상 파일 경로")
    ap.add_argument("--format", default="ncnn", choices=["ncnn", "pt", "onnx"])
    ap.add_argument("--imgsz", type=int, default=320)
    ap.add_argument("--weights", default="yolo11n.pt", help="가중치 파일 (학습한 best.pt 를 Pi 로 복사해 지정; 기본 학습 전 yolo11n.pt)")
    ap.add_argument("--frames", type=int, default=300)
    ap.add_argument("--warmup", type=int, default=20)
    ap.add_argument("--threads", type=int, default=0, help="torch 스레드 수 (0 = 기본값). pt 형식에만 적용")
    a = ap.parse_args()
    if a.threads and a.format == "pt":
        import torch; torch.set_num_threads(a.threads)
    model = load_model(a.format, a.imgsz, a.weights)
    one, two = [], []
    for i, im in enumerate(frames(a.source, a.frames, a.warmup)):
        crops = {s: im[y0:y1, x0:x1] for s, (x0, y0, x1, y1) in ROI.items()}
        t0 = time.perf_counter()
        model.predict(np.ascontiguousarray(crops["L"]), imgsz=a.imgsz, verbose=False)
        t1 = time.perf_counter()
        model.predict(np.ascontiguousarray(crops["R"]), imgsz=a.imgsz, verbose=False)
        t2 = time.perf_counter()
        if i >= a.warmup:
            one.append((t1 - t0) * 1000); two.append((t2 - t0) * 1000)
    if not one: sys.exit("프레임을 못 읽었습니다")
    host = platform.node() or "host"
    od = ROOT / "outputs/bench_yolo"; od.mkdir(parents=True, exist_ok=True)
    with open(od / f"{a.format}_{host}.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["frame", "roi1_ms", "roi2_ms"])
        for k, (p, q) in enumerate(zip(one, two)): w.writerow([k, f"{p:.2f}", f"{q:.2f}"])
    s1, s2 = stats(one), stats(two)
    print(f"\n[YOLO 속도] host={host} machine={platform.machine()} format={a.format} imgsz={a.imgsz} 가중치={a.weights} 프레임={s1['n']}")
    print("| 경우 | 평균 ms | 중앙값 ms | 95% ms | 최대 ms | 기준선 17ms 더하면 30fps(33ms) 안? |")
    print("|---|---|---|---|---|---|")
    for name, s in [("ROI 1개 (손 있는 잎만)", s1), ("ROI 2개 (양쪽 잎 매 프레임)", s2)]:
        ok = "예" if s["p95"] + 17 <= 33.3 else "아니오"
        print(f"| {name} | {s['mean']:.1f} | {s['p50']:.1f} | {s['p95']:.1f} | {s['max']:.1f} | {ok} (95% 기준) |")
    print(f"저장: {od / f'{a.format}_{host}.csv'}")


if __name__ == "__main__":
    main()
