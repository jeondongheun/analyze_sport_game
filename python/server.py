# server.py
from flask import Flask, request, jsonify
from ultralytics import YOLO
import tensorflow as tf
import cv2
import numpy as np
import base64
import threading
import json
import os

# --- 1. 우리가 만든 분석 로직 임포트 ---
from analysis_logic import PlayerDatabase

app = Flask(__name__)

# --- 2. 전역 변수 설정 ---
VIDEO_PATH = ""
cap = None
# C#으로 보낼 최종 데이터 (프레임 + 선수 정보)
current_frame_data = {
    "frame_base64": "",
    "players": []
}
data_lock = threading.Lock() # 스레드 간 데이터 충돌 방지
selected_track_id = None # C#에서 하이라이트로 선택한 선수

# --- 3. 모델 로드 (서버 시작 시 1회만 실행) ---
# ⚠️ TODO: 아래 경로들은 실제 학습된 모델 파일 경로로 수정해야 합니다.
TRACKER_MODEL_PATH = r"C:\Users\weg09\source\repos\analyze_sport_game\python\models\best.pt"
JERSEY_MODEL_PATH = r"C:\Users\weg09\source\repos\analyze_sport_game\python\models\jersey_recognizer_v4.h5"
JERSEY_MAPPING_PATH = r"C:\Users\weg09\source\repos\analyze_sport_game\python\models\jersey_recognizer_v4_class_indices.json"

# --- [신규] 4. 호모그래피 행렬(H) 로드 ---
# ⚠️ TODO: 이 행렬은 'find_homography_tool.py'로 직접 구한
# 실제 H 행렬로 교체해야 합니다. 이것은 단지 예시 플레이스홀더입니다.
# (픽셀 좌표 -> 미터 단위 BEV 좌표)
H_MATRIX = np.array([
    [ 4.060557e-02, -1.601912e-01, -1.538549e+00],
    [ 1.329871e-02, -1.005226e-01,  8.146635e+00],
    [ 1.627464e-03, -1.131606e-02,  1.000000e+00],
], dtype=np.float32)

try:
    print("서버 시작... 모델을 로드합니다.")
    if not os.path.exists(TRACKER_MODEL_PATH):
        raise FileNotFoundError(f"트래커 모델을 찾을 수 없습니다: {TRACKER_MODEL_PATH}")
    if not os.path.exists(JERSEY_MODEL_PATH):
        raise FileNotFoundError(f"등번호 모델을 찾을 수 없습니다: {JERSEY_MODEL_PATH}")
    if not os.path.exists(JERSEY_MAPPING_PATH):
        raise FileNotFoundError(f"등번호 매핑 파일을 찾을 수 없습니다: {JERSEY_MAPPING_PATH}")

    # 1. 선수 트래킹 모델 로드
    tracker_model = YOLO(TRACKER_MODEL_PATH)
    
    # 2. 등번호 인식 모델 로드
    jersey_model = tf.keras.models.load_model(JERSEY_MODEL_PATH)
    
    # 3. 등번호 해독표(class_indices) 로드
    with open(JERSEY_MAPPING_PATH, 'r') as f:
        class_indices = json.load(f)
        # { "0": 0, "1": 1, ... } -> { 0: "0", 1: "1" } 형태로 뒤집기 (예측 결과(인덱스) -> 등번호(문자열))
        index_to_jersey = {v: k for k, v in class_indices.items()}

    print("✅ 모든 모델 로드 성공.")
    print("✅ 호모그래피 행렬 로드됨 (정적).")

except Exception as e:
    print(f"❌ 치명적 오류: 모델 로드 실패. 서버를 종료합니다. {e}")
    # (실제 환경에서는 여기서 서버 실행을 중단해야 함)
    # exit(1)


# --- 5. 비디오 처리 백그라운드 스레드 ---
def process_video():
    global cap, current_frame_data, selected_track_id, VIDEO_PATH, H_MATRIX
    
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        print(f"오류: {VIDEO_PATH}를 열 수 없음")
        return

    # --- [중요] 분석 엔진(DB) 인스턴스 생성 ---
    # (비디오가 시작될 때마다 새로 생성)
    player_db = PlayerDatabase()

    print("비디오 처리를 시작합니다...")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break # 비디오 끝
        
        # (성능을 위해 프레임 크기 조절 - 선택 사항)
        # frame = cv2.resize(frame, (1280, 720))

        # --- 6. YOLO 트래킹 실행 ---
        results = tracker_model.track(frame, persist=True, verbose=False, tracker="bytetrack.yaml")
        
        frame_players_list = [] # C#으로 보낼 현재 프레임의 선수 목록
        
        if results[0].boxes.id is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            track_ids = results[0].boxes.id.cpu().numpy().astype(int)

            for box, track_id in zip(boxes, track_ids):
                
                # --- 7. [핵심 수정] 분석 로직 호출 (H_MATRIX 전달) ---
                # 모든 복잡한 계산(등번호, 거리, 컨디션)을 analysis_logic.py에 위임
                player_data = player_db.update_player(
                    track_id, 
                    box, 
                    frame, 
                    H_MATRIX,  # <-- [신규] H 행렬 전달
                    jersey_model, 
                    index_to_jersey
                )
                
                frame_players_list.append(player_data)

                # --- 8. 시각화 (Visualization) ---
                x1, y1, x2, y2 = map(int, box)
                
                # C#으로 보낼 데이터를 기반으로 레이블 생성
                label = f"ID: {player_data['Id']} (등번호: {player_data['JerseyNumber']})"
                # [수정] 거리 형식을 "F1"(소수점 1자리)으로 변경
                stats_label = f"D: {player_data['Distance']:.1f}m | {player_data['Condition']}"
                
                # C#에서 선택한 선수만 하이라이트
                if str(track_id) == str(selected_track_id):
                    # 선택된 선수 (녹색, 두껍게)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
                    cv2.putText(frame, label, (x1, y1 - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(frame, stats_label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    # 나머지 선수 (파란색)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
                    cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)

        
        # --- 9. 프레임 Base64 인코딩 ---
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80]) # 품질 80으로 압축
        frame_base64 = base64.b64encode(buffer).decode('utf-8')

        # --- 10. 전역 변수에 결과 저장 (Lock 사용) ---
        with data_lock:
            current_frame_data["frame_base64"] = frame_base64
            current_frame_data["players"] = frame_players_list
            
    # 비디오 처리 완료
    cap.release()
    print("비디오 처리가 완료되었습니다.")


# --- 6. API 엔드포인트 정의 ---

# (C#) 분석 시작 요청
@app.route('/start_analysis', methods=['POST'])
def start_analysis():
    global VIDEO_PATH, cap
    
    # 이전에 실행 중인 비디오가 있으면 중지
    if cap is not None and cap.isOpened():
        cap.release()
        
    data = request.json
    VIDEO_PATH = data.get('video_path')
    
    if not VIDEO_PATH or not os.path.exists(VIDEO_PATH):
        return jsonify({"error": "유효하지 않은 비디오 경로"}), 400
        
    # 백그라운드 스레드에서 비디오 처리 시작
    threading.Thread(target=process_video, daemon=True).start()
    
    return jsonify({"message": "분석 시작됨"}), 200

# (C#) 실시간 데이터 요청 (C#의 타이머가 주기적으로 호출)
@app.route('/get_update', methods=['GET'])
def get_update():
    global current_frame_data
    
    # 현재 저장된 프레임과 데이터를 즉시 반환
    with data_lock:
        response_data = current_frame_data.copy()
        
    return jsonify(response_data)

# (C#) 특정 선수 선택 (하이라이트 요청)
@app.route('/select_player', methods=['POST'])
def select_player():
    global selected_track_id
    data = request.json
    selected_track_id = data.get('track_id')
    print(f"--- 하이라이트 선수 변경: ID {selected_track_id} ---")
    return jsonify({"message": f"선수 {selected_track_id} 선택됨"}), 200


if __name__ == '__main__':
    print("Flask 서버를 시작합니다. http://127.0.0.1:5000")
    # C# 앱과 통신하기 위해 0.0.0.0으로 호스트
    # debug=False로 해야 스레드가 두 번 실행되지 않습니다.
    app.run(host='0.0.0.0', port=5000, debug=False)