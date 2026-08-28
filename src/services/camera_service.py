import base64
import datetime
import math
import os
import cv2
import mediapipe as mp
import numpy as np


POSE_CONNECTIONS = [
    # Head & Face
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),
    (9, 10),
    # Torso
    (11, 12), (11, 23), (12, 24), (23, 24),
    # Left Arm
    (11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19),
    # Right Arm
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20),
    # Left Leg
    (23, 25), (25, 27), (27, 29), (27, 31), (29, 31),
    # Right Leg
    (24, 26), (26, 28), (28, 30), (28, 32), (30, 32),
]


class TrackedItem:
    def __init__(self, track_id: int, bbox: tuple, hand_origin: str, start_frame: int, init_wrist: tuple):
        self.track_id = track_id
        self.bbox_history = [bbox]  # List of (x, y, w, h)
        self.wrist_history = [init_wrist] # List of wrist (x, y) coords
        self.hand_origin = hand_origin  # 'left', 'right', or None
        self.start_frame = start_frame
        self.last_frame = start_frame
        self.missed_frames = 0
        self.is_confirmed_drop = False
        self.has_triggered_alert = False

    @property
    def current_bbox(self) -> tuple:
        return self.bbox_history[-1]

    @property
    def current_center(self) -> tuple:
        x, y, w, h = self.bbox_history[-1]
        return (x + w // 2, y + h // 2)

    @property
    def initial_center(self) -> tuple:
        x, y, w, h = self.bbox_history[0]
        return (x + w // 2, y + h // 2)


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
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=250, varThreshold=35, detectShadows=False
        )
        self.pending_litter_event = None
        self.last_event_time = 0.0
        self.simulation_auto_trigger = False  # Prevent fake event spam in simulation

        # Multi-frame object trajectory tracking
        self.tracks: list[TrackedItem] = []
        self.next_track_id = 1

        # MediaPipe Pose Tasks API setup
        from pathlib import Path
        model_path = Path(__file__).resolve().parent.parent / "models" / "pose_landmarker_lite.task"
        if not model_path.exists():
            # Fallback check relative to cwd
            alt_path = Path("src/models/pose_landmarker_lite.task").resolve()
            if alt_path.exists():
                model_path = alt_path

        try:
            BaseOptions = mp.tasks.BaseOptions
            PoseLandmarkerOptions = mp.tasks.vision.PoseLandmarkerOptions
            VisionRunningMode = mp.tasks.vision.RunningMode
            options = PoseLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(model_path)),
                running_mode=VisionRunningMode.IMAGE,
            )
            self.pose_landmarker = mp.tasks.vision.PoseLandmarker.create_from_options(options)
        except Exception as e:
            print(f"[CameraService] Failed to initialize PoseLandmarker: {e}")
            self.pose_landmarker = None

        self.connect_webcam()

    def connect_webcam(self) -> bool:
        """Attempt to open physical webcam on index 0, 1, or 2."""
        if self.cap and self.cap.isOpened():
            self.cap.release()

        for idx in range(3):
            for backend in [cv2.CAP_DSHOW, cv2.CAP_ANY, cv2.CAP_MSMF]:
                try:
                    cap = cv2.VideoCapture(idx, backend)
                    if cap.isOpened():
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)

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
            frame = self._generate_synthetic_frame()

        # Execute pose detection and robust trajectory analysis
        frame = self._analyze_and_detect_litter_drops(frame, draw_ai_boxes)

        # Mirror image horizontally if enabled
        if is_mirrored:
            frame = cv2.flip(frame, 1)

        # Convert BGR frame to JPEG Base64
        ret, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ret:
            return ""

        return base64.b64encode(buffer).decode("utf-8")

    def _analyze_and_detect_litter_drops(self, frame: np.ndarray, draw_ai_boxes: bool) -> np.ndarray:
        """
        Robust Multi-Frame Trajectory and Pose Detection Engine:
        1. Estimates pose skeleton using MediaPipe.
        2. Visualizes bones, joints, and hand locations.
        3. Excludes moving body contours (legs/feet/arms) to avoid false triggers.
        4. Tracks candidate objects starting from wrists over multiple consecutive frames.
        5. Verifies downward gravity motion and detachment before confirming litter violation.
        """
        h, w, _ = frame.shape
        now_time = datetime.datetime.now().timestamp()

        person_bbox = None
        left_wrist = None
        right_wrist = None
        hip_y = None
        body_points = []

        if self.using_webcam and self.pose_landmarker:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            try:
                results = self.pose_landmarker.detect(mp_image)
            except Exception:
                results = None

            if results and results.pose_landmarks and len(results.pose_landmarks) > 0:
                landmarks = results.pose_landmarks[0]

                # Extract landmark coordinates
                coords = {}
                for idx, lm in enumerate(landmarks):
                    if lm.visibility > 0.35:
                        lx = int(np.clip(lm.x * w, 0, w - 1))
                        ly = int(np.clip(lm.y * h, 0, h - 1))
                        coords[idx] = (lx, ly)
                        body_points.append((lx, ly))

                # Draw skeleton connections
                if draw_ai_boxes and coords:
                    for start_idx, end_idx in POSE_CONNECTIONS:
                        if start_idx in coords and end_idx in coords:
                            pt1 = coords[start_idx]
                            pt2 = coords[end_idx]
                            # Cyan-green skeleton bones
                            cv2.line(frame, pt1, pt2, (0, 220, 150), 2, cv2.LINE_AA)

                    # Draw joint keypoints
                    for idx, (lx, ly) in coords.items():
                        if idx in (15, 16):  # Wrists (highlighted in yellow-gold)
                            cv2.circle(frame, (lx, ly), 6, (0, 215, 255), -1)
                            cv2.circle(frame, (lx, ly), 8, (255, 255, 255), 1)
                        else:
                            cv2.circle(frame, (lx, ly), 3, (0, 255, 128), -1)

                # Wrists (15=Left, 16=Right)
                if 15 in coords:
                    left_wrist = coords[15]
                if 16 in coords:
                    right_wrist = coords[16]

                # Hip Level for ground/drop relative elevation
                if 23 in coords and 24 in coords:
                    hip_y = (coords[23][1] + coords[24][1]) // 2
                elif 23 in coords:
                    hip_y = coords[23][1]
                elif 24 in coords:
                    hip_y = coords[24][1]

                # Bounding box of person
                if body_points:
                    x_list = [p[0] for p in body_points]
                    y_list = [p[1] for p in body_points]
                    px = max(0, min(x_list) - 15)
                    py = max(0, min(y_list) - 20)
                    pw = min(w - px, max(x_list) - px + 30)
                    ph = min(h - py, max(y_list) - py + 25)
                    person_bbox = (px, py, pw, ph)

            # Background motion segmentation for moving objects
            fg_mask = self.bg_subtractor.apply(frame)
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_DILATE, kernel)

            # Find motion contours
            contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            candidate_boxes = []

            # Build body polygon mask if person detected
            body_hull = None
            if len(body_points) >= 4:
                body_hull = cv2.convexHull(np.array(body_points, dtype=np.int32))

            for c in contours:
                area = cv2.contourArea(c)
                # Size filter: small/medium dropped objects (e.g. cups, cans, wrappers, bottles)
                if 120 < area < 2400:
                    bx, by, bw, bh = cv2.boundingRect(c)
                    cx = bx + bw // 2
                    cy = by + bh // 2

                    # Exclude contours directly inside the human body hull (e.g. clothes, legs moving)
                    if body_hull is not None:
                        dist_to_hull = cv2.pointPolygonTest(body_hull, (float(cx), float(cy)), measureDist=True)
                        # If inside body hull or right on the boundary, skip to prevent false alarms
                        if dist_to_hull > -10.0:
                            continue

                    candidate_boxes.append((bx, by, bw, bh))

            # --- MULTI-FRAME TRAJECTORY TRACKER ---
            self._update_tracks(candidate_boxes, left_wrist, right_wrist, hip_y)

        # Evaluate current confirmed drops or active violations
        active_drop_box = None
        has_new_violation = False

        for track in self.tracks:
            if track.is_confirmed_drop:
                active_drop_box = track.current_bbox
                if not track.has_triggered_alert:
                    has_new_violation = True
                    track.has_triggered_alert = True

        # Draw UI bounding boxes & status indicators
        if draw_ai_boxes:
            if person_bbox:
                px, py, pw, ph = person_bbox
                cv2.rectangle(frame, (px, py), (px + pw, py + ph), (228, 112, 33), 1)
                # Status pill above person
                status_label = "Person • Monitoring Hands"
                cv2.putText(
                    frame,
                    status_label,
                    (px + 4, max(18, py - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42,
                    (228, 112, 33),
                    1,
                    cv2.LINE_AA,
                )

            # Draw Hand Safety Zones (Subtle circles around wrists)
            for wrist in [left_wrist, right_wrist]:
                if wrist:
                    cv2.circle(frame, wrist, 24, (0, 220, 100), 1, cv2.LINE_AA)

            # Draw Active Tracking Paths / Trajectories
            for track in self.tracks:
                if len(track.bbox_history) >= 2:
                    for i in range(1, len(track.bbox_history)):
                        x1, y1, w1, h1 = track.bbox_history[i - 1]
                        x2, y2, w2, h2 = track.bbox_history[i]
                        pt_a = (x1 + w1 // 2, y1 + h1 // 2)
                        pt_b = (x2 + w2 // 2, y2 + h2 // 2)
                        line_color = (0, 0, 255) if track.is_confirmed_drop else (0, 215, 255)
                        cv2.line(frame, pt_a, pt_b, line_color, 2, cv2.LINE_AA)

                # Draw track bounding box
                bx, by, bw, bh = track.current_bbox
                if track.is_confirmed_drop:
                    # RED VIOLATION BOX
                    cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (26, 26, 210), 3)
                    cv2.rectangle(frame, (bx - 1, max(0, by - 22)), (bx + 200, max(22, by)), (26, 26, 210), -1)
                    cv2.putText(
                        frame,
                        "LITTER DROP DETECTED",
                        (bx + 4, max(16, by - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.44,
                        (255, 255, 255),
                        1,
                        cv2.LINE_AA,
                    )
                elif len(track.bbox_history) >= 2:
                    # YELLOW IN-FLIGHT TRACKING BOX
                    cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (0, 215, 255), 1)
                    cv2.putText(
                        frame,
                        "Tracking Object...",
                        (bx + 2, max(14, by - 4)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.38,
                        (0, 215, 255),
                        1,
                        cv2.LINE_AA,
                    )

            # Top Status Banner Overlay
            if active_drop_box:
                cv2.rectangle(frame, (0, 0), (w, 32), (26, 26, 210), -1)
                cv2.putText(
                    frame,
                    "ALARM: LITTERING VIOLATION CONFIRMED",
                    (12, 22),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )

        # Trigger new violation event into GUI logs with 8-second cooldown
        if has_new_violation and (now_time - self.last_event_time > 8.0):
            self.last_event_time = now_time
            face_crop = self.extract_face_crop_base64(frame, person_bbox)
            ts_str = datetime.datetime.now().strftime("%H:%M:%S")

            self.pending_litter_event = {
                "id": f"det-{int(now_time)}",
                "title": "Littering Violation (Object Dropped)",
                "confidence": "96%",
                "timestamp": ts_str,
                "location": f"Sector 1 {'Webcam' if self.using_webcam else 'Plaza'}",
                "is_flagged": True,
                "action_text": "Review Violation",
                "face_crop_base64": face_crop,
            }

        return frame

    def _update_tracks(
        self,
        candidate_boxes: list[tuple],
        left_wrist: tuple,
        right_wrist: tuple,
        hip_y: int,
    ):
        """
        Updates multi-frame object trajectories:
        - Associates candidates with existing tracks based on Euclidean distance.
        - Identifies objects that detached from the left or right hand.
        - Verifies downward falling kinematics across consecutive frames.
        """
        current_frame = self.frame_count
        unmatched_candidates = list(candidate_boxes)

        # 1. Match candidates with existing active tracks
        for track in self.tracks:
            best_match_idx = -1
            min_dist = float("inf")
            tx, ty = track.current_center

            for idx, cand in enumerate(unmatched_candidates):
                cx = cand[0] + cand[2] // 2
                cy = cand[1] + cand[3] // 2
                dist = math.hypot(cx - tx, cy - ty)
                if dist < 65.0 and dist < min_dist:
                    min_dist = dist
                    best_match_idx = idx

            if best_match_idx >= 0:
                matched_box = unmatched_candidates.pop(best_match_idx)
                track.bbox_history.append(matched_box)
                active_w = left_wrist if track.hand_origin == "left" else right_wrist
                track.wrist_history.append(active_w)
                track.last_frame = current_frame
                track.missed_frames = 0

                # Check if this track qualifies as a confirmed litter drop
                if not track.is_confirmed_drop:
                    self._check_track_drop_kinematics(track, left_wrist, right_wrist, hip_y)
            else:
                track.missed_frames += 1

        # 2. Check remaining candidates for initial Hand Release (T0)
        for cand in unmatched_candidates:
            cx = cand[0] + cand[2] // 2
            cy = cand[1] + cand[3] // 2

            hand_origin = None
            init_w = None
            if left_wrist:
                d_left = math.hypot(cx - left_wrist[0], cy - left_wrist[1])
                if d_left < 55.0:
                    hand_origin = "left"
                    init_w = left_wrist

            if right_wrist and not hand_origin:
                d_right = math.hypot(cx - right_wrist[0], cy - right_wrist[1])
                if d_right < 55.0:
                    hand_origin = "right"
                    init_w = right_wrist

            # If near hand, initiate a new tracked object candidate
            if hand_origin:
                new_track = TrackedItem(
                    track_id=self.next_track_id,
                    bbox=cand,
                    hand_origin=hand_origin,
                    start_frame=current_frame,
                    init_wrist=init_w,
                )
                self.next_track_id += 1
                self.tracks.append(new_track)

        # 3. Clean up stale or expired tracks (missed > 6 frames or completed)
        self.tracks = [
            t
            for t in self.tracks
            if (current_frame - t.last_frame < 7 and len(t.bbox_history) < 60)
        ]

    def _check_track_drop_kinematics(
        self,
        track: TrackedItem,
        left_wrist: tuple,
        right_wrist: tuple,
        hip_y: int,
    ):
        """
        Verify multi-frame physical kinematics of dropped item:
        1. Originated near hand.
        2. Tracked across >= 4 frames.
        3. Clear downward vertical movement (y_end - y_start > 25px).
        4. Separation distance from wrist has expanded.
        5. Reached below or near hip/lower torso elevation.
        """
        if not track.hand_origin or len(track.bbox_history) < 4:
            return

        y_coords = [b[1] + b[3] // 2 for b in track.bbox_history]
        y_start = y_coords[0]
        y_end = y_coords[-1]
        delta_y = y_end - y_start

        # Downward motion check (must fall a significant distance)
        if delta_y < 35:
            return

        # Consecutive downward frame steps (gravity pulls straight down)
        downward_steps = sum(1 for i in range(1, len(y_coords)) if y_coords[i] >= y_coords[i - 1] - 3)
        if downward_steps / (len(y_coords) - 1) < 0.75:
            return

        # Check if the hand is moving downwards WITH the object (e.g. waving or lowering hand)
        valid_wrists = [w for w in track.wrist_history if w is not None]
        if len(valid_wrists) >= 2:
            wrist_start_y = valid_wrists[0][1]
            wrist_end_y = valid_wrists[-1][1]
            wrist_delta_y = wrist_end_y - wrist_start_y
            
            # If the wrist ALSO moved down, the object must fall significantly FURTHER/FASTER than the wrist.
            # If wrist moved down 50px, and object moved down 60px -> they are holding it and moving hand.
            # Object needs to fall at least 45px MORE than the wrist fell to be a true drop.
            if wrist_delta_y > 0 and delta_y < wrist_delta_y + 45:
                return

        # Distance from origin wrist is increasing (Object detachment check)
        active_wrist = left_wrist if track.hand_origin == "left" else right_wrist
        if active_wrist:
            cur_cx, cur_cy = track.current_center
            _, _, cur_w, cur_h = track.current_bbox
            
            # The object center must move significantly away from the wrist.
            # Stricter dynamic threshold based on object size, minimum 110px.
            dist_to_wrist = math.hypot(cur_cx - active_wrist[0], cur_cy - active_wrist[1])
            detachment_threshold = max(110.0, max(cur_w, cur_h) * 1.1)
            
            if dist_to_wrist < detachment_threshold:
                # Still in hand or too close to be confirmed as dropped
                return
                
            # A dropped object MUST be physically falling below the hand level.
            # If the object center is above or level with the wrist, they are holding it.
            if cur_cy < active_wrist[1] + 30:
                return

        # Descent check: either descending past hip level or falling significantly
        if (hip_y and y_end > hip_y - 20) or delta_y > 60:
            track.is_confirmed_drop = True

    def consume_litter_event(self) -> dict:
        """Consume pending real-time litter event for GUI update."""
        event = self.pending_litter_event
        self.pending_litter_event = None
        return event

    def _generate_synthetic_frame(self) -> np.ndarray:
        """
        High quality synthetic AI plaza monitoring frame.
        Passive visualization - does not spam false alarms into GUI log.
        """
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
        t = self.frame_count * 0.04
        ped_x = int(250 + math.sin(t) * 120)
        ped_y = 170

        # Pedestrian figure
        cv2.circle(img, (ped_x + 20, ped_y + 15), 10, (80, 80, 80), -1)
        cv2.rectangle(img, (ped_x + 10, ped_y + 25), (ped_x + 30, ped_y + 70), (0, 88, 190), -1)
        cv2.line(img, (ped_x + 15, ped_y + 70), (ped_x + 12, ped_y + 110), (40, 40, 40), 3)
        cv2.line(img, (ped_x + 25, ped_y + 70), (ped_x + 28, ped_y + 110), (40, 40, 40), 3)

        # Simulated AI status overlay
        cv2.putText(
            img,
            "SIMULATION FEED - AREA CLEAR",
            (20, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 140, 60),
            2,
            cv2.LINE_AA,
        )

        return img

    def extract_face_crop_base64(self, frame: np.ndarray = None, person_bbox: tuple = None) -> str:
        """Extract high-resolution full scene screenshot without cropping."""
        if frame is None:
            if self.last_valid_frame is not None:
                frame = self.last_valid_frame.copy()
            else:
                frame = self._generate_synthetic_frame()

        full_frame = frame.copy()
        ret, buffer = cv2.imencode(".jpg", full_frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if not ret:
            return ""
        return base64.b64encode(buffer).decode("utf-8")

    def release(self):
        if self.cap and self.cap.isOpened():
            self.cap.release()

