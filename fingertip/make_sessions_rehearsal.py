"""리허설용 sessions.csv: data/pilot/20261201_pi 클립마다 가짜 사람 ID dummy_<클립>. (실제 촬영에서는 사람이 직접 작성: video,person,session,bg_video,action)
focus_test 제외. empty 클립은 손 없는 프레임 공급용."""
import csv
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; PD = ROOT / "data/pilot/20261201_pi"
with open(ROOT / "fingertip/sessions_rehearsal.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["video", "person", "session", "bg_video", "action"])
    for p in sorted(PD.glob("*.mp4")):
        if p.stem == "focus_test": continue
        w.writerow([p.relative_to(ROOT), f"dummy_{p.stem}", "pilot_pi_1201", (PD / "empty_01.mp4").relative_to(ROOT), p.stem])
print("sessions_rehearsal.csv 작성")
