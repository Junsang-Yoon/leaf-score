"""빈 화면 영상(mp4)에서 중앙값 배경 이미지 만들기: python realtime/make_bg_median.py empty.mp4 out.jpg  (부위 지도 만들 때 사용)"""
import sys, cv2, numpy as np
cap = cv2.VideoCapture(sys.argv[1]); fr = []; i = 0
while True:
    ok, im = cap.read()
    if not ok: break
    if i % 4 == 0: fr.append(im)
    i += 1
cv2.imwrite(sys.argv[2], np.median(np.stack(fr), axis=0).astype(np.uint8)); print("saved", sys.argv[2], len(fr), "frames")
