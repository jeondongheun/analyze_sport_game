# analysis_logic.py
import numpy as np
import cv2

# ⚠️ [제거] 이 상수는 더 이상 사용하지 않습니다.
# PIXELS_TO_METERS_RATIO = 0.05 

# 최근 N 프레임(약 5초) 동안의 활동량을 보기 위한 프레임 수
RECENT_FRAME_WINDOW = 150 

class PlayerDatabase:
    """
    모든 선수의 누적 데이터를 관리하는 클래스
    """
    def __init__(self):
        # key: track_id, value: 선수 데이터 딕셔너리
        self.players = {}

    def _recognize_jersey(self, player_data, frame, box, jersey_model, index_to_jersey):
        """
        등번호를 인식합니다. (기존 코드와 동일)
        """
        if player_data["jersey"] is not None:
            return 

        try:
            x1, y1, x2, y2 = map(int, box)
            cropped_player = frame[y1:y2, x1:x2]
            
            img_resized = cv2.resize(cropped_player, (64, 64))
            img_normalized = img_resized / 255.0
            img_batch = np.expand_dims(img_normalized, axis=0)
            
            prediction = jersey_model.predict(img_batch, verbose=0)
            pred_index = np.argmax(prediction)
            
            jersey_number = index_to_jersey.get(pred_index, "N/A")
            
            player_data["jersey"] = jersey_number
            
        except Exception as e:
            pass 

    def _calculate_distance(self, player_data, current_ground_point_pixel, H):
        """
        [수정됨] 호모그래피를 사용해 누적 이동 거리를 계산합니다.
        """
        
        # 1. [핵심] 픽셀 좌표를 BEV(미터) 좌표로 변환
        #    cv2.perspectiveTransform을 위해 (1, 1, 2) 형태로 변환
        pixel_pt_reshaped = np.float32([current_ground_point_pixel]).reshape(-1, 1, 2)
        
        # H 행렬을 사용해 변환 수행
        bev_pt = cv2.perspectiveTransform(pixel_pt_reshaped, H)
        
        # 결과 [[[x_m, y_m]]] 를 [x_m, y_m] 형태로 변환
        current_bev_pos = bev_pt[0][0]
        
        # 2. BEV 좌표(미터)를 리스트에 저장
        player_data["positions"].append(current_bev_pos)
        
        if len(player_data["positions"]) > 1:
            # 직전 위치 (미터)와 현재 위치 (미터)
            prev_pos = player_data["positions"][-2]
            curr_pos = player_data["positions"][-1]
            
            # 3. [핵심] 미터 좌표간의 실제 거리 계산 (비율 필요 없음)
            dist_meters = np.linalg.norm(curr_pos - prev_pos)
            
            # 4. 총 거리에 누적
            player_data["distance"] += dist_meters

    def _analyze_condition(self, player_data):
        """
        [수정됨] BEV 좌표(미터)를 기반으로 컨디션을 분석합니다.
        """
        total_distance = player_data["distance"]
        positions = player_data["positions"] # 'positions'는 이제 BEV (미터) 좌표임
        
        current_intensity = "분석 중..."
        
        if len(positions) > RECENT_FRAME_WINDOW:
            recent_positions = positions[-RECENT_FRAME_WINDOW:] # 최근 150개 (미터) 위치
            recent_distance_meters = 0.0
            
            for i in range(1, len(recent_positions)):
                # [핵심] 픽셀 변환 비율 없이, 미터 좌표간의 거리를 바로 계산
                dist_m = np.linalg.norm(recent_positions[i] - recent_positions[i-1])
                recent_distance_meters += dist_m
            
            # (5초(150프레임)간 이동 거리 기준 - 이 기준은 실제 테스트하며 조절 필요)
            if recent_distance_meters > 35:       # 5초간 35m 이상 (시속 ~25km)
                current_intensity = "전력 질주"
            elif recent_distance_meters > 15:     # 5초간 15m 이상 (시속 ~11km)
                current_intensity = "뛰는 중"
            elif recent_distance_meters > 5:      # 5초간 5m 이상 (시속 ~3.6km)
                current_intensity = "걷는 중"
            else:
                current_intensity = "정지/대기"
        
        # --- 전체 피로도 기반 최종 컨디션 판정 (기존과 동일) ---
        if total_distance > 8000: # 8km 이상
            player_data["condition"] = f"탈진 ({current_intensity})"
        elif total_distance > 5000: # 5km 이상
            player_data["condition"] = f"지침 ({current_intensity})"
        elif total_distance > 2000: # 2km 이상
            player_data["condition"] = f"보통 ({current_intensity})"
        else:
            player_data["condition"] = f"활발함 ({current_intensity})"


    def update_player(self, track_id, box, frame, H, jersey_model, index_to_jersey):
        """
        [수정됨] 서버가 호출할 메인 함수. H 행렬을 인자로 받습니다.
        """
        # 1. DB에 없으면 새로 등록
        if track_id not in self.players:
            self.players[track_id] = {
                "id_str": str(track_id),
                "jersey": None,
                "positions": [], # 이제 (x_m, y_m) 미터 좌표가 저장됨
                "distance": 0.0,
                "condition": "분석 중..."
            }
        
        player_data = self.players[track_id]
        
        # 2. [핵심] 현재 위치 (선수 발밑 픽셀 좌표) 계산
        x1, y1, x2, y2 = map(int, box)
        # (x_center, y_bottom)
        current_ground_point_pixel = np.array([(x1 + x2) / 2, y2]) 

        # 3. 등번호 인식 (필요한 경우에만)
        self._recognize_jersey(player_data, frame, box, jersey_model, index_to_jersey)
        
        # 4. [수정됨] 거리 계산 (H 행렬과 발밑 픽셀 좌표 전달)
        self._calculate_distance(player_data, current_ground_point_pixel, H)
        
        # 5. [수정됨] 컨디션 분석 (BEV 좌표 기반으로 동작)
        self._analyze_condition(player_data)

        # 6. C#으로 보낼 최종 데이터 반환 (기존과 동일)
        return {
            "Id": player_data["id_str"],
            "JerseyNumber": player_data["jersey"],
            "Distance": player_data["distance"],
            "Condition": player_data["condition"]
        }