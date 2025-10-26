import cv2
import numpy as np
import sys

# --- 1. 설정 ---
# ⚠️ TODO: H 행렬을 계산할 비디오 파일 경로
VIDEO_PATH = r"C:\Users\weg09\source\repos\analyze_sport_game\data\1_720p.mkv"

# 축구 경기장 표준 규격 (미터 단위)
# 페널티 박스 폭: 40.32m, 길이: 16.5m
PENALTY_BOX_WIDTH = 40.32
PENALTY_BOX_LENGTH = 16.5

# 우리가 정의할 BEV 좌표계 (미터 단위)
# (0, 0)을 페널티 박스 좌측 상단으로 가정
bev_points = np.array([
    [0, 0],                             # 1. 왼쪽 위
    [PENALTY_BOX_WIDTH, 0],             # 2. 오른쪽 위
    [0, PENALTY_BOX_LENGTH],            # 3. 왼쪽 아래
    [PENALTY_BOX_WIDTH, PENALTY_BOX_LENGTH] # 4. 오른쪽 아래
], dtype=np.float32)

# --- 전역 변수 ---
image_points = [] # 클릭한 픽셀 좌표를 저장할 리스트
frame_orig = None # 선택된 프레임을 저장할 변수
frame_copy = None # 클릭 표시용 복사본

def mouse_callback(event, x, y, flags, param):
    """마우스 클릭 이벤트를 처리하는 함수"""
    global image_points, frame_copy
    if event == cv2.EVENT_LBUTTONDOWN:
        if len(image_points) < 4:
            # 클릭한 위치 저장 및 표기
            image_points.append((x, y))
            cv2.circle(frame_copy, (x, y), 5, (0, 255, 0), -1)
            cv2.putText(frame_copy, f"{len(image_points)}", (x+5, y-5), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.imshow("Homography Tool", frame_copy)
            
            print(f"클릭 {len(image_points)}: (x={x}, y={y})")
            
            if len(image_points) == 4:
                calculate_homography()

def calculate_homography():
    """4개 점이 모두 클릭되면 호모그래피를 계산하는 함수"""
    global image_points, bev_points, frame_orig
    
    print("\n--- 4개 점 클릭 완료. 호모그래피 계산 ---")
    
    # 1. np.array로 변환
    src_pts = np.array(image_points, dtype=np.float32)
    dst_pts = bev_points
    
    # 2. 호모그래피 행렬 계산
    H, mask = cv2.findHomography(src_pts, dst_pts)
    
    print("\n[성공] 아래 행렬을 복사하여 server.py에 붙여넣으세요:")
    print("H_MATRIX = np.array([")
    for row in H:
        # e: 지수 표기법으로 출력
        print(f"    [{row[0]: e}, {row[1]: e}, {row[2]: e}],") 
    print("], dtype=np.float32)\n")
    
    # 3. (선택) BEV 변환 테스트
    # 1미터를 10픽셀로 표현하여 (가로, 세로) 크기 지정
    bev_width = int(PENALTY_BOX_WIDTH * 10) 
    bev_height = int(PENALTY_BOX_LENGTH * 10)
    
    test_bev_image = cv2.warpPerspective(frame_orig, H, (bev_width, bev_height)) 
    cv2.imshow("Test BEV", test_bev_image)
    print("테스트용 BEV 이미지를 확인하세요. (q 누르면 종료)")


# --- 메인 스크립트 ---
cap = cv2.VideoCapture(VIDEO_PATH)
if not cap.isOpened():
    print(f"오류: 비디오를 열 수 없습니다. {VIDEO_PATH}")
    sys.exit()

print("--- 호모그래피 캘리브레이션 도구 ---")
print("키보드 'n'을 눌러 다음 프레임으로 이동하세요.")
print("보정(calibration)에 적합한 프레임이 나오면 's'를 누르세요.")
print("키보드 'q'를 누르면 종료됩니다.")

frame_selected = False

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("비디오의 끝에 도달했습니다. 다시 시작합니다.")
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0) # 비디오 처음으로 되감기
        continue

    # 원본 프레임 복사본에 안내 텍스트 표시
    frame_display = frame.copy() 
    cv2.putText(frame_display, "Press 'n' (Next), 's' (Select), 'q' (Quit)", 
                (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    
    # (선택) 창이 너무 크면 리사이즈
    # frame_display = cv2.resize(frame_display, (1280, 720)) 
    
    cv2.imshow("Frame Selection", frame_display)

    key = cv2.waitKey(0) & 0xFF # 키 입력 대기 (0이므로 키 누를 때까지 무한 대기)

    if key == ord('n'):
        continue # 다음 프레임으로
    elif key == ord('s'):
        frame_orig = frame.copy() # 원본 프레임을 보정용으로 선택
        frame_selected = True
        print("프레임 선택됨. 캘리브레이션을 시작합니다.")
        break # 프레임 선택 루프 탈출
    elif key == ord('q'):
        break # 프로그램 종료

cap.release() # 비디오 파일 닫기
cv2.destroyWindow("Frame Selection") # 프레임 선택 창 닫기

if frame_selected:
    # --- 캘리브레이션 단계 (프레임이 선택된 경우에만 실행) ---
    frame_copy = frame_orig.copy() # 클릭 표시용 복사본
    
    cv2.namedWindow("Homography Tool")
    cv2.setMouseCallback("Homography Tool", mouse_callback)

    print("\n--- 캘리브레이션 단계 ---")
    print("페널티 박스의 네 모서리를 **순서대로** 클릭하세요:")
    print("  1. 왼쪽 위  ->  2. 오른쪽 위")
    print("  3. 왼쪽 아래 ->  4. 오른쪽 아래")
    print("---------------------------------------")

    cv2.imshow("Homography Tool", frame_copy)
    
    # 사용자가 4점을 모두 클릭하고, BEV 창을 q로 닫을 때까지 대기
    cv2.waitKey(0) 
    cv2.destroyAllWindows()
else:
    print("프레임이 선택되지 않아 프로그램을 종료합니다.")