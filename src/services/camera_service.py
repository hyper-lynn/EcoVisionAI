import base64
import datetime
import math
import cv2
import mediapipe as mp
import numpy as np


class CameraService:
    def __init__(self, camera_index: int = 0, is_mirrored: bool = True):
        self.camera_index = camera_index
        self.cap = None
        self.using_webcam = False
        self.status_text = "Simulated AI Feed"
        self.frame_count = 0
        self.failed_read_count = 0
        self.last_valid_frame = None
        self.is_mirrored = is_mirrored
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(history=300, varThreshold=30, detectShadows=False)
        self.pending_litter_event = None
        self.last_event_time = 0.0
        # MediaPipe Pose tasks API
        import os
        model_path = os.path.join('src', 'models', 'pose_landmarker_lite.task')
        BaseOptions = mp.tasks.BaseOptions
        PoseLandmarkerOptions = mp.tasks.vision.PoseLandmarkerOptions
        VisionRunningMode = mp.tasks.vision.RunningMode
        options = PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=VisionRunningMode.IMAGE)
        self.pose_landmarker = mp.tasks.vision.PoseLandmarker.create_from_options(options)
        self.mp_drawing = mp.solutions.drawing_utils if hasattr(mp, 'solutions') else None
        
        self.connect_webcam()

    def connect_webcam(self) -> bool:
        """Attempt to open physical webcam on index 0, 1, or 2."""
        if self.cap and self.cap.isOpened():
            self.cap.release()

        # Try indices 0, 1, 2 with DSHOW and DEFAULT backends
        for idx in range(3):
            for backend in [cv2.CAP_DSHOW, cv2.CAP_ANY, cv2.CAP_MSMF]:
                try:
                    cap = cv2.VideoCapture(idx, backend)
                    if cap.isOpened():
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
                        
                        # Test reading initial frames
                        for _ in range(5):
                            ret, frame = cap.read()
                            if ret and frame is not None:
                                self.cap = cap
                                self.camera_index = idx
                                self.using_webcam = True
                                self.failed_read_count = 0
                                self.last_valid_frame = frame.copy()
                                self.status_text = f"Webcam Live (Cam {idx})"
                                return True
                        cap.release()
                except Exception:
                    pass

        self.using_webcam = False
        self.status_text = "AI Simulated Feed"
        return False

    def get_frame(self, draw_ai_boxes: bool = True, is_mirrored: bool = True) -> str:
        self.frame_count += 1
        frame = None

        if self.using_webcam and self.cap and self.cap.isOpened():
            ret, captured_frame = self.cap.read()
            if ret and captured_frame is not None:
                frame = captured_frame
                self.last_valid_frame = captured_frame.copy()
                self.failed_read_count = 0
            else:
                self.failed_read_count += 1
                if self.failed_read_count < 10 and self.last_valid_frame is not None:
                    frame = self.last_valid_frame.copy()
                else:
                    self.using_webcam = False
                    self.status_text = "AI Simulated Feed (Webcam Disconnected)"

        if frame is None:
            # High quality synthetic AI plaza monitoring frame
            frame = self._generate_synthetic_frame()

        # Dynamic motion & object drop analysis
        frame = self._analyze_and_detect_litter_drops(frame, draw_ai_boxes)

        # Mirror image horizontally if enabled
        if is_mirrored:
            frame = cv2.flip(frame, 1)

        # Convert BGR frame to JPEG Base64
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ret:
            return ""

        return base64.b64encode(buffer).decode('utf-8')

    def _analyze_and_detect_litter_drops(self, frame: np.ndarray, draw_ai_boxes: bool) -> np.ndarray:
        """
        Analyze motion vectors and detect when an object is RELEASED/DROPPED from person.
        Holding an object triggers NO ALARM.
        Only object drop towards ground triggers ALARM!
        Now includes Pose Detection and Fire detection.
        """
        h, w, _ = frame.shape
        now_time = datetime.datetime.now().timestamp()

        person_bbox = None
        drop_bbox = None
        is_holding_object = False
        is_hand_released_drop = False
        
        is_fire_detected = False
        fire_bbox = None
        
        left_wrist = None
        right_wrist = None

        if self.using_webcam:
            # --- POSE DETECTION (MediaPipe Tasks API) ---
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            try:
                results = self.pose_landmarker.detect(mp_image)
            except Exception:
                results = None
            
            if results and results.pose_landmarks and len(results.pose_landmarks) > 0:
                landmarks = results.pose_landmarks[0]
                
                if draw_ai_boxes:
                    for lm in landmarks:
                        lx, ly = int(lm.x * w), int(lm.y * h)
                        cv2.circle(frame, (lx, ly), 2, (0, 255, 0), -1)
                        
                # Derive person bounding box from landmarks
                x_coords = [lm.x for lm in landmarks if lm.visibility > 0.3]
                y_coords = [lm.y for lm in landmarks if lm.visibility > 0.3]
                
                if x_coords and y_coords:
                    px = max(0, int(min(x_coords) * w))
                    py = max(0, int(min(y_coords) * h))
                    pw = min(w - px, int(max(x_coords) * w) - px)
                    ph = min(h - py, int(max(y_coords) * h) - py)
                    person_bbox = (px, py, pw, ph)
                
                # Extract wrists (Index 15=LEFT_WRIST, 16=RIGHT_WRIST)
                l_w = landmarks[15]
                r_w = landmarks[16]
                if l_w.visibility > 0.3:
                    left_wrist = (int(l_w.x * w), int(l_w.y * h))
                if r_w.visibility > 0.3:
                    right_wrist = (int(r_w.x * w), int(r_w.y * h))
            # ----------------------

            # Real-time background motion analysis for live webcam (for objects/fire)
            fg_mask = self.bg_subtractor.apply(frame)
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
            
            # --- FIRE DETECTION ---
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            lower_fire = np.array([0, 150, 150])
            upper_fire = np.array([35, 255, 255])
            fire_mask = cv2.inRange(hsv, lower_fire, upper_fire)
            
            fire_moving = cv2.bitwise_and(fire_mask, fg_mask)
            
            fire_contours, _ = cv2.findContours(fire_moving, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in fire_contours:
                if cv2.contourArea(c) > 300:
                    x, y, w_box, h_box = cv2.boundingRect(c)
                    is_fire_detected = True
                    fire_bbox = (x, y, w_box, h_box)
                    break
            # ----------------------

            contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            small_drop_contours = []
            for c in contours:
                area = cv2.contourArea(c)
                if 80 < area < 1800:
                    x, y, cw, ch = cv2.boundingRect(c)
                    small_drop_contours.append((x, y, cw, ch))

            if person_bbox and small_drop_contours:
                px, py, pw, ph = person_bbox
                
                for dx, dy, dw, dh in small_drop_contours:
                    obj_cx = dx + dw // 2
                    obj_cy = dy + dh // 2
                    
                    # Calculate distance to nearest wrist
                    min_wrist_dist = float('inf')
                    for wrist in [left_wrist, right_wrist]:
                        if wrist:
                            dist = math.hypot(obj_cx - wrist[0], obj_cy - wrist[1])
                            min_wrist_dist = min(min_wrist_dist, dist)
                            
                    # Is the object completely outside the person's bounding box? (Separated/Split)
                    is_separated = (dx > px + pw) or (dx + dw < px) or (dy > py + ph)
                    
                    # Distance threshold based on screen width
                    threshold = max(w * 0.15, 80.0)
                    
                    if min_wrist_dist < threshold:
                        # Close to wrist -> Holding object
                        is_holding_object = True
                        drop_bbox = (dx, dy, dw, dh)
                    else:
                        # Far from wrist, separated from body, and falling -> Dropped
                        if is_separated and (dy > py + ph * 0.4):
                            # Ensure it is somewhat near the person horizontally (not a random background bird)
                            if abs(obj_cx - (px + pw // 2)) < max(pw * 2.5, w * 0.4):
                                is_hand_released_drop = True
                                drop_bbox = (dx, dy, dw, dh)
        else:
            # Synthetic simulation drop tracking
            t = self.frame_count * 0.05
            ped_x = int(250 + math.sin(t) * 120)
            ped_y = 170
            waste_x, waste_y = ped_x + 55, ped_y + 90

            person_bbox = (ped_x, ped_y, 40, 120)
            drop_bbox = (waste_x - 3, waste_y - 3, 20, 16)

            # In synthetic mode, alternate between holding in hand and dropping
            if (self.frame_count % 120) < 60:
                is_holding_object = True
                is_hand_released_drop = False
            else:
                is_holding_object = False
                is_hand_released_drop = True

        # Draw AI detection boxes if AI Model is ON
        if draw_ai_boxes:
            if person_bbox:
                px, py, pw, ph = person_bbox
                cv2.rectangle(frame, (px, py), (px + pw, py + ph), (228, 112, 33), 2)
                cv2.putText(frame, "Person Detected", (px + 4, py - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (228, 112, 33), 1, cv2.LINE_AA)

            if drop_bbox:
                dx, dy, dw, dh = drop_bbox
                if is_holding_object and not is_hand_released_drop:
                    # GREEN box: Holding object in hand -> NO ALARM
                    cv2.rectangle(frame, (dx, dy), (dx + dw, dy + dh), (16, 185, 129), 2)
                    cv2.putText(frame, "Holding Object (Normal)", (dx, dy - 8),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (16, 185, 129), 1, cv2.LINE_AA)
                elif is_hand_released_drop:
                    # BRIGHT RED box: Object drop detected -> ALARM TRIGGERED!
                    cv2.rectangle(frame, (dx, dy), (dx + dw, dy + dh), (26, 26, 186), 3)
                    cv2.rectangle(frame, (dx - 1, dy - 22), (dx + 190, dy), (26, 26, 186), -1)
                    cv2.putText(frame, "OBJECT DROPPED ALARM!", (dx + 4, dy - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
                                
            if is_fire_detected and fire_bbox:
                fx, fy, fw, fh = fire_bbox
                cv2.rectangle(frame, (fx, fy), (fx + fw, fy + fh), (0, 0, 255), 3)
                cv2.putText(frame, "FIRE DETECTED!", (fx, fy - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2, cv2.LINE_AA)

            # Top Alarm Banner Overlay
            if is_hand_released_drop or is_fire_detected:
                cv2.rectangle(frame, (0, 0), (w, 32), (26, 26, 186), -1)
                
                alert_msgs = []
                if is_hand_released_drop: alert_msgs.append("LITTER DETECTED")
                if is_fire_detected: alert_msgs.append("FIRE DETECTED")
                
                alert_text = "ALARM: " + " | ".join(alert_msgs)
                cv2.putText(frame, alert_text, (12, 22),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)

        # Trigger new Event ONLY when (8 second cooldown)
        has_new_event = (is_hand_released_drop or is_fire_detected)
        if has_new_event and (now_time - self.last_event_time > 8.0):
            self.last_event_time = now_time
            
            if is_hand_released_drop:
                face_crop = self.extract_face_crop_base64(frame, person_bbox)
            else:
                face_crop = ""

            ts_str = datetime.datetime.now().strftime("%H:%M:%S")
            
            if is_fire_detected:
                title = "Fire Hazard Detected"
            else:
                title = "Littering Violation (Object Dropped)"
                
            self.pending_litter_event = {
                "id": f"det-{int(now_time)}",
                "title": title,
                "confidence": "97%",
                "timestamp": ts_str,
                "location": f"Sector 1 {'Webcam' if self.using_webcam else 'Plaza'}",
                "is_flagged": True,
                "action_text": "Review Hazard" if is_fire_detected else "Review Violation",
                "face_crop_base64": face_crop,
            }

        return frame

    def consume_litter_event(self) -> dict:
        """Consume pending real-time litter event for GUI update."""
        event = self.pending_litter_event
        self.pending_litter_event = None
        return event

    def _generate_synthetic_frame(self) -> np.ndarray:
        h, w = 360, 640
        img = np.zeros((h, w, 3), dtype=np.uint8)

        # Background gradient (modern plaza)
        for y in range(h):
            r = int(240 - (y / h) * 45)
            g = int(245 - (y / h) * 45)
            b = int(248 - (y / h) * 35)
            img[y, :] = (b, g, r)

        # Draw plaza ground grid lines
        grid_color = (210, 215, 220)
        for x in range(0, w, 40):
            cv2.line(img, (x, 180), (x - 80, h), grid_color, 1)
        for y in range(180, h, 30):
            cv2.line(img, (0, y), (w, y), grid_color, 1)

        # Architectural building background
        cv2.rectangle(img, (50, 40), (220, 180), (225, 230, 235), -1)
        cv2.rectangle(img, (50, 40), (220, 180), (180, 190, 200), 2)
        cv2.rectangle(img, (400, 20), (600, 180), (220, 225, 230), -1)
        cv2.rectangle(img, (400, 20), (600, 180), (180, 190, 200), 2)

        # Modern Waste Bin Container at plaza
        bin_x, bin_y = 350, 220
        cv2.rectangle(img, (bin_x, bin_y), (bin_x + 35, bin_y + 50), (60, 60, 60), -1)
        cv2.rectangle(img, (bin_x + 4, bin_y - 8), (bin_x + 31, bin_y), (0, 180, 100), -1)

        # Moving pedestrian simulation
        t = self.frame_count * 0.05
        ped_x = int(250 + math.sin(t) * 120)
        ped_y = 170

        # Pedestrian figure
        cv2.circle(img, (ped_x + 20, ped_y + 15), 10, (80, 80, 80), -1)
        cv2.rectangle(img, (ped_x + 10, ped_y + 25), (ped_x + 30, ped_y + 70), (0, 88, 190), -1)
        cv2.line(img, (ped_x + 15, ped_y + 70), (ped_x + 12, ped_y + 110), (40, 40, 40), 3)
        cv2.line(img, (ped_x + 25, ped_y + 70), (ped_x + 28, ped_y + 110), (40, 40, 40), 3)

        # Dropped waste item simulation
        waste_x, waste_y = ped_x + 55, ped_y + 90
        cv2.rectangle(img, (waste_x, waste_y), (waste_x + 14, waste_y + 10), (30, 30, 180), -1)

        return img

    def extract_face_crop_base64(self, frame: np.ndarray = None, person_bbox: tuple = None) -> str:
        """Extract high-resolution full scene screenshot without cropping."""
        if frame is None:
            if self.last_valid_frame is not None:
                frame = self.last_valid_frame.copy()
            else:
                frame = self._generate_synthetic_frame()

        full_frame = frame.copy()
        ret, buffer = cv2.imencode('.jpg', full_frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if not ret:
            return ""
        return base64.b64encode(buffer).decode('utf-8')

    def release(self):
        if self.cap and self.cap.isOpened():
            self.cap.release()
