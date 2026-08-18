import asyncio
import datetime
import flet as ft
from state import MonitorState
from services.camera_service import CameraService
from services.arduino_service import ArduinoService
from views.arduino_settings import ArduinoSettingsModal

# Design System Colors from Design/monitor/monitor.md
PRIMARY = "#006c49"            # Eco Green
PRIMARY_CONTAINER = "#10b981"
SECONDARY = "#2170e4"          # Tech Blue
BACKGROUND = "#f7f9fb"
SURFACE = "#ffffff"
SURFACE_CONTAINER = "#eceef0"
SURFACE_CONTAINER_HIGH = "#e6e8ea"
ON_SURFACE = "#191c1e"
ON_SURFACE_VARIANT = "#3c4a42"
ERROR = "#ba1a1a"


@ft.component
def TopHeader():
    return ft.Container(
        height=64,
        padding=ft.Padding.only(left=24, right=24),
        bgcolor=SURFACE,
        border=ft.Border(bottom=ft.BorderSide(1, SURFACE_CONTAINER_HIGH)),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                # Brand Logo
                ft.Row(
                    spacing=12,
                    controls=[
                        ft.Icon(ft.Icons.ECO, color=PRIMARY, size=28),
                        ft.Text(
                            "EcoVision AI",
                            size=22,
                            weight=ft.FontWeight.BOLD,
                            color=PRIMARY,
                        ),
                    ],
                ),
                # Desktop Navigation Links
                ft.Row(
                    spacing=8,
                    controls=[
                        ft.Button(
                            content=ft.Row(
                                [ft.Icon(ft.Icons.DASHBOARD_OUTLINED, size=18), ft.Text("Dashboard")],
                                spacing=8,
                            ),
                            style=ft.ButtonStyle(color=ON_SURFACE_VARIANT),
                        ),
                        ft.Button(
                            content=ft.Row(
                                [ft.Icon(ft.Icons.VIDEOCAM, size=18, color=PRIMARY), ft.Text("Monitor", color=PRIMARY)],
                                spacing=8,
                            ),
                            bgcolor=SURFACE_CONTAINER_HIGH,
                        ),
                        ft.Button(
                            content=ft.Row(
                                [ft.Icon(ft.Icons.HISTORY, size=18), ft.Text("Logs")],
                                spacing=8,
                            ),
                            style=ft.ButtonStyle(color=ON_SURFACE_VARIANT),
                        ),
                        ft.Button(
                            content=ft.Row(
                                [ft.Icon(ft.Icons.ANALYTICS_OUTLINED, size=18), ft.Text("Analytics")],
                                spacing=8,
                            ),
                            style=ft.ButtonStyle(color=ON_SURFACE_VARIANT),
                        ),
                    ],
                ),
                # User Profile & Notifications
                ft.Row(
                    spacing=12,
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.NOTIFICATIONS_OUTLINED,
                            icon_color=ON_SURFACE_VARIANT,
                            tooltip="Notifications",
                        ),
                        ft.CircleAvatar(
                            content=ft.Icon(ft.Icons.PERSON, color=SURFACE),
                            bgcolor=PRIMARY,
                            radius=18,
                        ),
                    ],
                ),
            ],
        ),
    )


@ft.component
def SectorSidebar(state: MonitorState):
    def select_sector(sector_name: str):
        state.active_sector = sector_name

    sector_items = []
    for sec in state.sectors:
        is_active = sec["name"] == state.active_sector
        sector_items.append(
            ft.Container(
                border_radius=8,
                padding=12,
                bgcolor=SURFACE_CONTAINER if is_active else SURFACE,
                border=ft.Border.all(1, PRIMARY if is_active else "transparent"),
                on_click=lambda _e, s=sec["name"]: select_sector(s),
                content=ft.Row(
                    spacing=12,
                    controls=[
                        ft.Icon(
                            sec["icon"],
                            color=PRIMARY if is_active else ON_SURFACE_VARIANT,
                            size=22,
                        ),
                        ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text(
                                    sec["name"],
                                    size=14,
                                    weight=ft.FontWeight.W_600,
                                    color=PRIMARY if is_active else ON_SURFACE,
                                ),
                                ft.Text(
                                    sec["status"],
                                    size=12,
                                    color=PRIMARY if is_active else ON_SURFACE_VARIANT,
                                ),
                            ],
                        ),
                    ],
                ),
            )
        )

    return ft.Container(
        width=250,
        padding=16,
        content=ft.Column(
            spacing=12,
            controls=[
                ft.Text(
                    "SECTORS",
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=ON_SURFACE_VARIANT,
                ),
                *sector_items,
                ft.Divider(height=20, color=SURFACE_CONTAINER_HIGH),
                ft.Container(
                    border_radius=8,
                    padding=12,
                    bgcolor=SURFACE,
                    border=ft.Border.all(1, "transparent"),
                    on_click=lambda _e: setattr(state, "is_arduino_settings_open", True),
                    content=ft.Row(
                        spacing=12,
                        controls=[
                            ft.Icon(ft.Icons.CABLE, color=ON_SURFACE_VARIANT, size=22),
                            ft.Text("Arduino Setup", size=14, weight=ft.FontWeight.W_600, color=ON_SURFACE),
                        ],
                    ),
                ),
                # System Status Card at bottom
                ft.Container(
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=16,
                    border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
                    content=ft.Column(
                        spacing=8,
                        controls=[
                            ft.Text("System Status", size=14, weight=ft.FontWeight.W_600),
                            ft.Row(
                                spacing=8,
                                controls=[
                                    ft.Container(
                                        width=10,
                                        height=10,
                                        border_radius=5,
                                        bgcolor=PRIMARY_CONTAINER,
                                    ),
                                    ft.Text("AI Engine Online", size=12, color=PRIMARY, weight=ft.FontWeight.W_600),
                                ],
                            ),
                            ft.Text(
                                f"Processing {int(state.fps)}fps • Latency {state.latency_ms}ms",
                                size=12,
                                color=ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                ),
            ],
        ),
    )


@ft.component
def CenterMonitor(state: MonitorState, camera_svc: CameraService):
    def toggle_camera(_e):
        state.camera_active = not state.camera_active

    def toggle_mirror(_e):
        state.is_mirrored = not state.is_mirrored

    def toggle_ai(_e):
        state.ai_detecting = not state.ai_detecting

    def try_reconnect_webcam(_e):
        success = camera_svc.connect_webcam()
        if success:
            state.camera_active = True

    def open_fullscreen_stream(_e=None):
        if state.latest_frame_base64:
            state.fullscreen_image_b64 = state.latest_frame_base64
            state.is_fullscreen_image_open = True

    # Camera Feed Display with gapless playback to prevent flickering
    feed_content = (
        ft.Image(
            src=state.latest_frame_base64,
            fit=ft.BoxFit.CONTAIN,
            gapless_playback=True,
            expand=True,
        )
        if (state.camera_active and state.latest_frame_base64)
        else ft.Container(
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.VIDEOCAM_OFF, size=64, color=ON_SURFACE_VARIANT),
                    ft.Text("Camera Stream Paused", size=18, color=ON_SURFACE_VARIANT),
                ],
            ),
        )
    )

    is_real_webcam = camera_svc.using_webcam

    return ft.Container(
        expand=True,
        padding=16,
        content=ft.Column(
            spacing=16,
            controls=[
                # Live AI Monitor Header Bar
                ft.Container(
                    bgcolor=SURFACE,
                    padding=16,
                    border_radius=12,
                    border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=4,
                                controls=[
                                    ft.Text("Live AI Monitor", size=22, weight=ft.FontWeight.BOLD, color=ON_SURFACE),
                                    ft.Text(state.sector_subtitle, size=14, color=ON_SURFACE_VARIANT),
                                ],
                            ),
                            ft.Row(
                                spacing=10,
                                controls=[
                                    # Mirror Mode Pill
                                    ft.Container(
                                        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                                        border_radius=20,
                                        bgcolor="#f0fdf4" if state.is_mirrored else SURFACE_CONTAINER,
                                        border=ft.Border.all(1, PRIMARY if state.is_mirrored else SURFACE_CONTAINER_HIGH),
                                        content=ft.Row(
                                            spacing=6,
                                            controls=[
                                                ft.Icon(
                                                    ft.Icons.FLIP,
                                                    size=14,
                                                    color=PRIMARY if state.is_mirrored else ON_SURFACE_VARIANT,
                                                ),
                                                ft.Text(
                                                    "MIRROR ON" if state.is_mirrored else "MIRROR OFF",
                                                    size=11,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=PRIMARY if state.is_mirrored else ON_SURFACE_VARIANT,
                                                ),
                                            ],
                                        ),
                                    ),
                                    # AI Detecting Pill
                                    ft.Container(
                                        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                                        border_radius=20,
                                        bgcolor="#eef4fe" if state.ai_detecting else SURFACE_CONTAINER,
                                        border=ft.Border.all(1, SECONDARY if state.ai_detecting else SURFACE_CONTAINER_HIGH),
                                        content=ft.Row(
                                            spacing=6,
                                            controls=[
                                                ft.Container(
                                                    width=8,
                                                    height=8,
                                                    border_radius=4,
                                                    bgcolor=SECONDARY if state.ai_detecting else ON_SURFACE_VARIANT,
                                                ),
                                                ft.Text(
                                                    "AI MODEL ON" if state.ai_detecting else "AI MODEL OFF",
                                                    size=11,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=SECONDARY if state.ai_detecting else ON_SURFACE_VARIANT,
                                                ),
                                            ],
                                        ),
                                    ),
                                    # Recording Pill
                                    ft.Container(
                                        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                                        border_radius=20,
                                        bgcolor="#fde8e8",
                                        border=ft.Border.all(1, ERROR),
                                        content=ft.Row(
                                            spacing=6,
                                            controls=[
                                                ft.Container(width=8, height=8, border_radius=4, bgcolor=ERROR),
                                                ft.Text(
                                                    "RECORDING",
                                                    size=11,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=ERROR,
                                                ),
                                            ],
                                        ),
                                    ),
                                ],
                            ),
                        ],
                    ),
                ),

                # Live Video Frame Container (Fixed 360px Height with responsive width)
                ft.Container(
                    height=360,
                    bgcolor="#181b1d",
                    border_radius=12,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
                    content=ft.Stack(
                        controls=[
                            feed_content,

                            # Top-Left Feed Source Status Badge
                            ft.Container(
                                top=12,
                                left=12,
                                bgcolor="rgba(0, 0, 0, 0.65)",
                                padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                                border_radius=6,
                                content=ft.Row(
                                    spacing=6,
                                    controls=[
                                        ft.Icon(
                                            ft.Icons.VIDEOCAM if is_real_webcam else ft.Icons.SENSORS,
                                            color=PRIMARY if is_real_webcam else SECONDARY,
                                            size=16,
                                        ),
                                        ft.Text(
                                            camera_svc.status_text,
                                            size=12,
                                            color=SURFACE,
                                            weight=ft.FontWeight.W_600,
                                        ),
                                    ],
                                ),
                            ),

                            # Top-Right Live UTC Timestamp
                            ft.Container(
                                top=12,
                                right=12,
                                bgcolor="rgba(0, 0, 0, 0.65)",
                                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                                border_radius=4,
                                content=ft.Text(
                                    state.current_timestamp,
                                    size=12,
                                    color=SURFACE,
                                    weight=ft.FontWeight.W_600,
                                ),
                            ),

                            # Overlay Controls bottom-left
                            ft.Container(
                                bottom=12,
                                left=12,
                                content=ft.Row(
                                    spacing=8,
                                    controls=[
                                        ft.Button(
                                            "Pause Stream" if state.camera_active else "Start Stream",
                                            icon=ft.Icons.PAUSE if state.camera_active else ft.Icons.PLAY_ARROW,
                                            on_click=toggle_camera,
                                        ),
                                        ft.Button(
                                            "Mirror: ON" if state.is_mirrored else "Mirror: OFF",
                                            icon=ft.Icons.FLIP,
                                            on_click=toggle_mirror,
                                            style=ft.ButtonStyle(
                                                bgcolor=PRIMARY if state.is_mirrored else SURFACE_CONTAINER_HIGH,
                                                color=SURFACE if state.is_mirrored else ON_SURFACE,
                                            ),
                                        ),
                                        ft.Button(
                                            "AI Model: ON" if state.ai_detecting else "AI Model: OFF",
                                            icon=ft.Icons.AUTO_AWESOME,
                                            on_click=toggle_ai,
                                            style=ft.ButtonStyle(
                                                bgcolor=SECONDARY if state.ai_detecting else SURFACE_CONTAINER_HIGH,
                                                color=SURFACE if state.ai_detecting else ON_SURFACE,
                                            ),
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.FULLSCREEN,
                                            icon_color=SURFACE,
                                            bgcolor="rgba(0, 0, 0, 0.65)",
                                            tooltip="View Stream Fullscreen Image",
                                            on_click=open_fullscreen_stream,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ),

                # Quick Stats Row Cards
                ft.Row(
                    spacing=16,
                    controls=[
                        # Total People Card
                        ft.Container(
                            expand=True,
                            padding=16,
                            bgcolor=SURFACE,
                            border_radius=12,
                            border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
                            content=ft.Column(
                                spacing=4,
                                controls=[
                                    ft.Text("TOTAL PEOPLE", size=11, weight=ft.FontWeight.BOLD, color=ON_SURFACE_VARIANT),
                                    ft.Text(f"{state.total_people}", size=28, weight=ft.FontWeight.BOLD, color=ON_SURFACE),
                                ],
                            ),
                        ),
                        # Litter Events Card
                        ft.Container(
                            expand=True,
                            padding=16,
                            bgcolor=SURFACE,
                            border_radius=12,
                            border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
                            content=ft.Column(
                                spacing=4,
                                controls=[
                                    ft.Text("LITTER EVENTS", size=11, weight=ft.FontWeight.BOLD, color=ON_SURFACE_VARIANT),
                                    ft.Text(f"{state.litter_events}", size=28, weight=ft.FontWeight.BOLD, color=ERROR),
                                ],
                            ),
                        ),
                        # Cleanliness Score Card
                        ft.Container(
                            expand=True,
                            padding=16,
                            bgcolor=SURFACE,
                            border_radius=12,
                            border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
                            content=ft.Column(
                                spacing=4,
                                controls=[
                                    ft.Text("CLEANLINESS SCORE", size=11, weight=ft.FontWeight.BOLD, color=ON_SURFACE_VARIANT),
                                    ft.Text(f"{state.cleanliness_score}%", size=28, weight=ft.FontWeight.BOLD, color=PRIMARY),
                                ],
                            ),
                        ),
                    ],
                ),
            ],
        ),
    )


@ft.component
def RightSidebar(state: MonitorState):
    def delete_detection(det_id: str):
        state.detections = [d for d in state.detections if d.id != det_id]
        state.litter_events = len([d for d in state.detections if d.is_flagged])

    def delete_all_detections(_e):
        state.detections = []
        state.litter_events = 0
        state.cleanliness_score = 100

    def open_inspection(item: DetectionItem):
        state.selected_detection = item
        state.is_modal_open = True

    detection_cards = []
    for item in state.detections:
        face_preview = (
            ft.Container(
                height=180,
                border_radius=10,
                bgcolor="#121517",
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                border=ft.Border.all(1, PRIMARY if item.is_flagged else SURFACE_CONTAINER_HIGH),
                on_click=lambda _e, it=item: open_inspection(it),
                content=ft.Stack(
                    controls=[
                        ft.Image(
                            src=item.face_crop_base64,
                            fit=ft.BoxFit.COVER,
                            expand=True,
                            gapless_playback=True,
                        ),
                        ft.Container(
                            bottom=6,
                            left=6,
                            bgcolor="rgba(0,0,0,0.75)",
                            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                            border_radius=6,
                            content=ft.Row(
                                spacing=4,
                                controls=[
                                    ft.Icon(ft.Icons.CAMERASWITCH, size=14, color="#10b981"),
                                    ft.Text("FULL SCENE SCREENSHOT", size=10, color=SURFACE, weight=ft.FontWeight.BOLD),
                                ],
                            ),
                        ),
                    ],
                ),
            )
            if item.face_crop_base64
            else None
        )

        detection_cards.append(
            ft.Container(
                bgcolor=SURFACE,
                border_radius=12,
                padding=12,
                border=ft.Border.all(1, ERROR if item.is_flagged else SURFACE_CONTAINER_HIGH),
                on_click=lambda _e, it=item: open_inspection(it),
                content=ft.Column(
                    spacing=10,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Row(
                                    spacing=6,
                                    controls=[
                                        ft.Icon(
                                            ft.Icons.REPORT_PROBLEM if item.is_flagged else ft.Icons.INFO,
                                            color=ERROR if item.is_flagged else SECONDARY,
                                            size=16,
                                        ),
                                        ft.Text(item.title, size=14, weight=ft.FontWeight.W_600, color=ON_SURFACE),
                                    ],
                                ),
                                ft.Row(
                                    spacing=2,
                                    controls=[
                                        ft.Text(item.confidence, size=13, weight=ft.FontWeight.BOLD, color=SECONDARY),
                                        ft.IconButton(
                                            icon=ft.Icons.DELETE_OUTLINE,
                                            icon_color=ERROR,
                                            icon_size=18,
                                            tooltip="Delete Record",
                                            on_click=lambda _e, item_id=item.id: delete_detection(item_id),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        ft.Text(f"{item.timestamp} • {item.location}", size=12, color=ON_SURFACE_VARIANT),
                        *( [face_preview] if face_preview else [] ),
                        ft.Button(
                            item.action_text,
                            icon=ft.Icons.FULLSCREEN,
                            on_click=lambda _e, it=item: open_inspection(it),
                            style=ft.ButtonStyle(
                                bgcolor=SECONDARY if item.is_flagged else SURFACE_CONTAINER_HIGH,
                                color=SURFACE if item.is_flagged else SECONDARY,
                            ),
                        ),
                    ],
                ),
            )
        )

    empty_placeholder = ft.Container(
        padding=24,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINED, size=48, color=PRIMARY),
                ft.Text("No Active Detections", size=14, weight=ft.FontWeight.W_600, color=ON_SURFACE_VARIANT),
                ft.Text("Area is clean and clear", size=12, color=ON_SURFACE_VARIANT),
            ],
        ),
    )

    return ft.Container(
        width=310,
        padding=16,
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=12,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(
                            spacing=6,
                            controls=[
                                ft.Icon(ft.Icons.LIST_ALT, size=16, color=SECONDARY),
                                ft.Text("REAL-TIME DETECTIONS", size=12, weight=ft.FontWeight.BOLD, color=ON_SURFACE_VARIANT),
                            ],
                        ),
                        ft.TextButton(
                            "Delete All",
                            icon=ft.Icons.DELETE_SWEEP,
                            style=ft.ButtonStyle(color=ERROR),
                            on_click=delete_all_detections,
                        ),
                    ],
                ),
                ft.Container(
                    expand=True,
                    content=ft.Column(
                        controls=detection_cards if detection_cards else [empty_placeholder],
                        scroll=ft.ScrollMode.AUTO,
                        spacing=12,
                    ),
                ),
            ],
        ),
    )


@ft.component
def FullScreenImageViewer(state: MonitorState):
    if not state.is_fullscreen_image_open or not state.fullscreen_image_b64:
        return ft.Container(visible=False)

    def close_fullscreen(_e=None):
        state.is_fullscreen_image_open = False

    return ft.Container(
        expand=True,
        bgcolor="rgba(0, 0, 0, 0.93)",
        alignment=ft.Alignment.CENTER,
        padding=24,
        on_click=close_fullscreen,
        content=ft.Stack(
            expand=True,
            controls=[
                # Fullscreen Image Display
                ft.Container(
                    alignment=ft.Alignment.CENTER,
                    content=ft.Image(
                        src=state.fullscreen_image_b64,
                        fit=ft.BoxFit.CONTAIN,
                        expand=True,
                        gapless_playback=True,
                    ),
                ),

                # Top Right Close Button
                ft.Container(
                    top=16,
                    right=16,
                    content=ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_color=SURFACE,
                        icon_size=28,
                        bgcolor="rgba(0, 0, 0, 0.65)",
                        tooltip="Close Fullscreen Image",
                        on_click=close_fullscreen,
                    ),
                ),

                # Bottom Badge
                ft.Container(
                    bottom=20,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Container(
                        bgcolor="rgba(0, 0, 0, 0.75)",
                        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                        border_radius=20,
                        border=ft.Border.all(1, PRIMARY),
                        content=ft.Row(
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.FULLSCREEN, color=PRIMARY, size=18),
                                ft.Text("FULLSCREEN HIGH-DEFINITION SNAPSHOT VIEW", size=12, color=SURFACE, weight=ft.FontWeight.BOLD),
                            ],
                        ),
                    ),
                ),
            ],
        ),
    )


@ft.component
def DetectionDetailModal(state: MonitorState):
    if not state.is_modal_open or not state.selected_detection:
        return ft.Container(visible=False)

    item = state.selected_detection

    def close_modal(_e=None):
        state.is_modal_open = False

    def delete_selected(_e=None):
        state.detections = [d for d in state.detections if d.id != item.id]
        state.litter_events = len([d for d in state.detections if d.is_flagged])
        state.is_modal_open = False

    def open_fullscreen_face(_e=None):
        if item.face_crop_base64:
            state.fullscreen_image_b64 = item.face_crop_base64
            state.is_fullscreen_image_open = True

    return ft.Container(
        expand=True,
        bgcolor="rgba(0, 0, 0, 0.75)",
        alignment=ft.Alignment.CENTER,
        padding=24,
        on_click=close_modal,
        content=ft.Container(
            width=540,
            bgcolor=SURFACE,
            border_radius=16,
            padding=24,
            border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
            on_click=lambda _e: None,
            shadow=ft.BoxShadow(blur_radius=30, color="rgba(0, 0, 0, 0.25)"),
            content=ft.Column(
                spacing=16,
                controls=[
                    # Header
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=8,
                                controls=[
                                    ft.Icon(ft.Icons.REPORT_PROBLEM, color=ERROR, size=24),
                                    ft.Text("Littering Violation Full Inspection", size=18, weight=ft.FontWeight.BOLD, color=ON_SURFACE),
                                ],
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_color=ON_SURFACE_VARIANT,
                                on_click=close_modal,
                            ),
                        ],
                    ),
                    ft.Divider(height=1, color=SURFACE_CONTAINER_HIGH),

                    # High-Res Full Face Snapshot Display (Click to Fullscreen)
                    ft.Container(
                        height=280,
                        bgcolor="#121517",
                        border_radius=12,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        border=ft.Border.all(2, PRIMARY if item.is_flagged else SURFACE_CONTAINER_HIGH),
                        on_click=open_fullscreen_face,
                        tooltip="Click to View Fullscreen Image",
                        content=ft.Stack(
                            controls=[
                                ft.Image(
                                    src=item.face_crop_base64,
                                    fit=ft.BoxFit.COVER,
                                    expand=True,
                                    gapless_playback=True,
                                ) if item.face_crop_base64 else ft.Container(
                                    alignment=ft.Alignment.CENTER,
                                    content=ft.Text("No Face Snapshot Available", color=ON_SURFACE_VARIANT),
                                ),
                                ft.Container(
                                    bottom=12,
                                    left=12,
                                    bgcolor="rgba(0,0,0,0.8)",
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                                    border_radius=6,
                                    content=ft.Row(
                                        spacing=6,
                                        controls=[
                                            ft.Icon(ft.Icons.FULLSCREEN, size=16, color="#10b981"),
                                            ft.Text("CLICK TO VIEW FULLSCREEN SS", size=11, color=SURFACE, weight=ft.FontWeight.BOLD),
                                        ],
                                    ),
                                ),
                            ],
                        ),
                    ),

                    # Inspection Info Grid
                    ft.Container(
                        bgcolor=SURFACE_CONTAINER,
                        padding=14,
                        border_radius=10,
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text("Violation Title:", size=13, color=ON_SURFACE_VARIANT),
                                        ft.Text(item.title, size=13, weight=ft.FontWeight.BOLD, color=ON_SURFACE),
                                    ],
                                ),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text("AI Confidence Score:", size=13, color=ON_SURFACE_VARIANT),
                                        ft.Text(item.confidence, size=13, weight=ft.FontWeight.BOLD, color=SECONDARY),
                                    ],
                                ),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text("Detection Timestamp:", size=13, color=ON_SURFACE_VARIANT),
                                        ft.Text(item.timestamp, size=13, weight=ft.FontWeight.W_600, color=ON_SURFACE),
                                    ],
                                ),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text("Camera / Sector:", size=13, color=ON_SURFACE_VARIANT),
                                        ft.Text(item.location, size=13, weight=ft.FontWeight.W_600, color=ON_SURFACE),
                                    ],
                                ),
                            ],
                        ),
                    ),

                    # Action buttons
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        spacing=10,
                        controls=[
                            ft.Button(
                                "Delete Record",
                                icon=ft.Icons.DELETE_OUTLINE,
                                on_click=delete_selected,
                                style=ft.ButtonStyle(bgcolor=ERROR, color=SURFACE),
                            ),
                            ft.Button(
                                "Close Inspection",
                                icon=ft.Icons.CHECK,
                                on_click=close_modal,
                                style=ft.ButtonStyle(bgcolor=PRIMARY, color=SURFACE),
                            ),
                        ],
                    ),
                ],
            ),
        ),
    )


@ft.component
def MonitorView():
    state, _ = ft.use_state(MonitorState())
    camera_svc, _ = ft.use_state(lambda: CameraService(0))
    arduino_svc, _ = ft.use_state(lambda: ArduinoService())

    # Initialize initial base64 frame immediately so image is NEVER blank
    if not state.latest_frame_base64:
        state.latest_frame_base64 = camera_svc.get_frame(
            draw_ai_boxes=state.ai_detecting,
            is_mirrored=state.is_mirrored,
        )
        if state.detections and not state.detections[0].face_crop_base64:
            state.detections[0].face_crop_base64 = camera_svc.extract_face_crop_base64()

    # Effect loop for live camera feed updates & timestamp ticks
    def camera_loop():
        running = True

        async def update_frames():
            while running:
                now = datetime.datetime.now(datetime.timezone.utc)
                new_ts = now.strftime("%Y-%m-%d %H:%M:%S UTC")
                if state.current_timestamp != new_ts:
                    state.current_timestamp = new_ts

                if state.camera_active:
                    frame_b64 = camera_svc.get_frame(
                        draw_ai_boxes=state.ai_detecting,
                        is_mirrored=state.is_mirrored,
                    )
                    if frame_b64:
                        state.latest_frame_base64 = frame_b64

                    # Check for dynamic real-time littering detection events
                    if state.ai_detecting:
                        event = camera_svc.consume_litter_event()
                        if event:
                            from state import DetectionItem
                            new_item = DetectionItem(
                                id=event["id"],
                                title=event["title"],
                                confidence=event["confidence"],
                                timestamp=event["timestamp"],
                                location=event["location"],
                                is_flagged=event["is_flagged"],
                                action_text=event["action_text"],
                                face_crop_base64=event["face_crop_base64"],
                            )
                            # Prepend to detection logs list
                            state.detections.insert(0, new_item)
                            if len(state.detections) > 10:
                                state.detections.pop()
                            state.litter_events = len([d for d in state.detections if d.is_flagged])
                            state.cleanliness_score = max(50, 100 - state.litter_events * 2)
                            
                            # Trigger Arduino Alert if connected
                            if event["is_flagged"]:
                                arduino_svc.trigger_litter_alert()

                await asyncio.sleep(0.06)

        task = asyncio.create_task(update_frames())

        def cleanup():
            nonlocal running
            running = False
            task.cancel()
            camera_svc.release()

        return cleanup

    ft.use_effect(camera_loop, [])

    return ft.View(
        route="/",
        can_pop=False,
        padding=0,
        controls=[
            ft.Stack(
                expand=True,
                controls=[
                    ft.Column(
                        expand=True,
                        spacing=0,
                        controls=[
                            TopHeader(),
                            ft.Row(
                                expand=True,
                                spacing=0,
                                alignment=ft.MainAxisAlignment.START,
                                vertical_alignment=ft.CrossAxisAlignment.START,
                                controls=[
                                    SectorSidebar(state),
                                    CenterMonitor(state, camera_svc),
                                    RightSidebar(state),
                                ],
                            ),
                        ],
                    ),
                    # Fullscreen Inspection Modal
                    DetectionDetailModal(state),
                    # Fullscreen Image Viewer Modal
                    FullScreenImageViewer(state),
                    # Arduino Settings Modal
                    ArduinoSettingsModal(state, arduino_svc),
                ],
            ),
        ],
    )
