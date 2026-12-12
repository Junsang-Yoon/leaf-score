# 손끝 라벨링 도구 추천: `fingertip/label_tool.py` (이 저장소에 포함, 외부 업로드 없음)

**추천 이유**: 우리 라벨은 "한 프레임에 접촉점 한 점 + 고정 크기 박스" 하나뿐이다. 범용 도구(Label Studio, CVAT, labelImg 등)는 박스를 직접 그려야 하고 크기가 제각각 되기 쉬우며, 설치·서버·계정·텔레메트리 설정을 따로 확인해야 한다. 이 도구는 (b2) 초안을 보여 주고 **점만 클릭하면 박스가 고정 크기로 옮겨진다**. 이미 설치된 `envs/yolo` (OpenCV) 로 돌아가고 모든 파일은 로컬에만 있다. (범용 도구와의 비교 시험은 하지 않았다.)

## 설치
추가 설치 없음. `envs/yolo` 에 OpenCV 가 들어 있다 (Ultralytics 의존성).

## 사용 순서
1. 프레임 추출 → 초안 라벨 → 분할 (`fingertip/` 의 extract_frames.py, prelabel.py, split.py). 라벨 작업은 **split 하기 전**에 `data/processed/fingertip/<이름>/labels_all/` 에서 한다 (split 은 이 폴더를 링크함).
2. 실행: `envs/yolo/bin/python fingertip/label_tool.py fingertip/config_<이름>.yaml --start-unreviewed`
3. 조작
   - 클릭: 손끝 **접촉점** 위치로 박스 이동 (라벨링 규칙서 초안: 손톱 앞끝이 아니라 실제로 잎에 닿는 지점)
   - `d`: 라벨 없음 ↔ 초안 복원 토글 (가려져서 접촉점이 안 보이면 라벨 없음)
   - 스페이스 / `n`: 저장 후 다음, `p`: 이전, `u`: 초안으로 되돌리기, `q`: 저장 후 종료
4. 첫 실행 때 초안이 `labels_draft/` 에 백업되고, 확인 상태(ok / edited / none)가 `reviewed.csv` 에 남는다. 중간에 끝내도 다음 실행에서 `--start-unreviewed` 로 이어서 한다.
5. 이중 라벨(전체의 10%)은 두 사람이 같은 이미지를 따로 작업해야 하므로 `labels_all` 을 복사해 각자 폴더로 쓰고 위치 차이를 계산한다 (계산법: `docs/labeling_rulebook_draft.md`). 이 복사·실행 스크립트는 아직 없음.

## 확인 못 한 것
- GUI(창·마우스)는 이 환경(헤드리스, 무인 작업)에서 실행해 보지 못했다. 라벨 읽기/쓰기 함수만 시험했다. 맥북에서 창이 안 뜨면 알려 달라. (OpenCV 기본 글꼴은 한글이 깨지므로 화면 문구는 영문 todo / ok / edited / none / NO LABEL 로 둠.)
