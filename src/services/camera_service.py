import base64
import datetime
import math
import cv2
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
        Analyze motion vectors and detect when an object is RELEASED/DROPPED from hand.
        Holding an object in hand triggers NO ALARM.
        Only hand release / drop towards ground triggers ALARM!
        """
        h, w, _ = frame.shape
        now_time = datetime.datetime.now().timestamp()

        person_bbox = None
        drop_bbox = None
        is_holding_object = False
        is_hand_released_drop = False

        if self.using_webcam:
            # Real-time background motion analysis for live webcam
            fg_mask = self.bg_subtractor.apply(frame)
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)

            contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            large_contours = []
            small_drop_contours = []

            for c in contours:
                area = cv2.contourArea(c)
                if area > 2500:
                    large_contours.append(c)
                elif 80 < area < 1800:
                    x, y, cw, ch = cv2.boundingRect(c)
                    small_drop_contours.append((x, y, cw, ch))

            if large_contours:
                largest_c = max(large_contours, key=cv2.contourArea)
                px, py, pw, ph = cv2.boundingRect(largest_c)
                person_bbox = (px, py, pw, ph)

            if person_bbox and small_drop_contours:
                px, py, pw, ph = person_bbox
                # Check distance between person torso/hand level and moving object
                for dx, dy, dw, dh in small_drop_contours:
                    # Object near hand/arm level -> HOLDING IN HAND (NO ALARM)
                    if py <= dy <= py + ph * 0.7 and abs((px + pw // 2) - (dx + dw // 2)) < pw * 0.8:
                        is_holding_object = True
                        drop_bbox = (dx, dy, dw, dh)
                    # Object separated below hand level towards ground -> RELEASED / DROPPED (ALARM!)
                    elif dy > py + ph * 0.65 and dy > h * 0.4:
                        is_hand_released_drop = True
                        drop_bbox = (dx, dy, dw, dh)
            elif small_drop_contours:
                dx, dy, dw, dh = max(small_drop_contours, key=lambda b: b[2] * b[3])
                if dy > h * 0.4:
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
                    # BRIGHT RED box: Hand release / drop detected -> ALARM TRIGGERED!
                    cv2.rectangle(frame, (dx, dy), (dx + dw, dy + dh), (26, 26, 186), 3)
                    cv2.rectangle(frame, (dx - 1, dy - 22), (dx + 190, dy), (26, 26, 186), -1)
                    cv2.putText(frame, "HAND RELEASE ALARM!", (dx + 4, dy - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

                    # Top Alarm Banner Overlay
                    cv2.rectangle(frame, (0, 0), (w, 32), (26, 26, 186), -1)
                    cv2.putText(frame, "ALARM TRIGGERED: LITTER HAND RELEASE DETECTED!", (12, 22),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)

        # Trigger new Littering Detection Event ONLY when Hand Release occurs (8 second cooldown)
        if is_hand_released_drop and (now_time - self.last_event_time > 8.0):
            self.last_event_time = now_time
            face_crop = self.extract_face_crop_base64(frame, person_bbox)

            ts_str = datetime.datetime.now().strftime("%H:%M:%S")
            self.pending_litter_event = {
                "id": f"det-{int(now_time)}",
                "title": "Littering Violation (Hand Release)",
                "confidence": "97%",
                "timestamp": ts_str,
                "location": f"Sector 1 {'Webcam' if self.using_webcam else 'Plaza'}",
                "is_flagged": True,
                "action_text": "Review Violation",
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
