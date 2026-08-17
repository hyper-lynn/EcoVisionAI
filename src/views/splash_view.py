import asyncio
import flet as ft
from state import SplashState
from services.model_service import ModelService

# Design System Colors
PRIMARY = "#006c49"            # Eco Green
PRIMARY_CONTAINER = "#10b981"
SECONDARY = "#2170e4"          # Tech Blue
BACKGROUND = "#f7f9fb"
SURFACE = "#ffffff"
SURFACE_CONTAINER_HIGH = "#e6e8ea"
ON_SURFACE = "#191c1e"
ON_SURFACE_VARIANT = "#3c4a42"


@ft.component
def SplashView():
    state, _ = ft.use_state(SplashState())
    model_svc, _ = ft.use_state(lambda: ModelService())

    def start_model_download():
        running = True

        async def progress_callback(status: str, progress_val: float, step: str, extra: dict):
            state.status_message = status
            state.progress = progress_val
            state.current_step = step

            # Update checklist item status if applicable
            m_id = extra.get("model_id")
            if m_id:
                for item in state.models_checklist:
                    if m_id in item["name"].lower() or (m_id == "yolov8_litter" and "Litter" in item["name"]) or (m_id == "yolov8_face" and "Face" in item["name"]) or (m_id == "byte_track" and "ByteTrack" in item["name"]):
                        item["status"] = extra.get("status", "Downloading")

        async def run_pipeline():
            await asyncio.sleep(0.2)
            success = await model_svc.prepare_models(progress_callback)
            if success and running:
                state.is_complete = True
                await asyncio.sleep(0.4)
                # Navigate seamlessly to main monitor view
                ft.context.page.navigate("/monitor")

        task = asyncio.create_task(run_pipeline())

        def cleanup():
            nonlocal running
            running = False
            task.cancel()

        return cleanup

    ft.use_effect(start_model_download, [])

    checklist_controls = []
    for item in state.models_checklist:
        is_ready = item["status"] == "Ready"
        is_downloading = item["status"] == "Downloading"

        checklist_controls.append(
            ft.Container(
                bgcolor=SURFACE,
                border_radius=8,
                padding=10,
                border=ft.Border.all(1, PRIMARY if is_ready else SURFACE_CONTAINER_HIGH),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(
                            spacing=10,
                            controls=[
                                ft.Icon(
                                    item["icon"],
                                    color=PRIMARY if is_ready else SECONDARY if is_downloading else ON_SURFACE_VARIANT,
                                    size=18,
                                ),
                                ft.Text(item["name"], size=12, weight=ft.FontWeight.W_600, color=ON_SURFACE),
                            ],
                        ),
                        ft.Row(
                            spacing=6,
                            controls=[
                                (
                                    ft.ProgressRing(width=12, height=12, stroke_width=2, color=SECONDARY)
                                    if is_downloading
                                    else ft.Icon(ft.Icons.CHECK_CIRCLE, color=PRIMARY, size=16)
                                    if is_ready
                                    else ft.Icon(ft.Icons.HOURGLASS_EMPTY, color=ON_SURFACE_VARIANT, size=16)
                                ),
                                ft.Text(
                                    item["status"],
                                    size=11,
                                    weight=ft.FontWeight.BOLD,
                                    color=PRIMARY if is_ready else SECONDARY if is_downloading else ON_SURFACE_VARIANT,
                                ),
                            ],
                        ),
                    ],
                ),
            )
        )

    return ft.View(
        route="/",
        can_pop=False,
        bgcolor=BACKGROUND,
        padding=0,
        controls=[
            ft.Container(
                expand=True,
                alignment=ft.Alignment.CENTER,
                padding=24,
                content=ft.Container(
                    width=460,
                    bgcolor=SURFACE,
                    border_radius=16,
                    padding=32,
                    border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
                    shadow=ft.BoxShadow(
                        blur_radius=20,
                        color="rgba(0, 0, 0, 0.08)",
                    ),
                    content=ft.Column(
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=20,
                        controls=[
                            # Brand Header Logo
                            ft.Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=12,
                                controls=[
                                    ft.Container(
                                        padding=12,
                                        border_radius=12,
                                        bgcolor="#f0fdf4",
                                        content=ft.Icon(ft.Icons.ECO, color=PRIMARY, size=36),
                                    ),
                                    ft.Column(
                                        spacing=2,
                                        controls=[
                                            ft.Text("EcoVision AI", size=26, weight=ft.FontWeight.BOLD, color=PRIMARY),
                                            ft.Text("AI Model Loader & Neural Pipeline", size=12, color=ON_SURFACE_VARIANT),
                                        ],
                                    ),
                                ],
                            ),

                            ft.Divider(height=1, color=SURFACE_CONTAINER_HIGH),

                            # Progress Ring & Percentage
                            ft.Column(
                                spacing=8,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Text(state.status_message, size=13, weight=ft.FontWeight.W_600, color=ON_SURFACE),
                                    ft.ProgressBar(
                                        value=state.progress,
                                        color=PRIMARY,
                                        bgcolor=SURFACE_CONTAINER_HIGH,
                                        height=8,
                                        border_radius=4,
                                    ),
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Text(state.current_step, size=11, color=ON_SURFACE_VARIANT),
                                            ft.Text(f"{int(state.progress * 100)}%", size=12, weight=ft.FontWeight.BOLD, color=PRIMARY),
                                        ],
                                    ),
                                ],
                            ),

                            # AI Models Verification Checklist
                            ft.Column(
                                spacing=8,
                                controls=[
                                    ft.Text("REQUIRED NEURAL MODELS", size=11, weight=ft.FontWeight.BOLD, color=ON_SURFACE_VARIANT),
                                    *checklist_controls,
                                ],
                            ),
                        ],
                    ),
                ),
            ),
        ],
    )
