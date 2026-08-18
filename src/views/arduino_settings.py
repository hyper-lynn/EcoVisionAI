import flet as ft
from state import MonitorState
from services.arduino_service import ArduinoService

PRIMARY = "#006c49"
SURFACE = "#ffffff"
SURFACE_CONTAINER_HIGH = "#e6e8ea"
ON_SURFACE = "#191c1e"
ON_SURFACE_VARIANT = "#3c4a42"
ERROR = "#ba1a1a"
SECONDARY = "#2170e4"

@ft.component
def ArduinoSettingsModal(state: MonitorState, arduino_svc: ArduinoService):
    if not state.is_arduino_settings_open:
        return ft.Container(visible=False)

    def close_modal(_e=None):
        state.is_arduino_settings_open = False

    def refresh_ports(_e=None):
        state.available_ports = arduino_svc.get_available_ports()

    def connect_port(_e):
        if state.arduino_port:
            success = arduino_svc.connect(state.arduino_port)
            state.is_arduino_connected = success

    def disconnect_port(_e):
        arduino_svc.disconnect()
        state.is_arduino_connected = False

    def on_port_change(e):
        state.arduino_port = e.control.value

    # Load initial ports if empty
    if not state.available_ports:
        state.available_ports = arduino_svc.get_available_ports()

    port_options = [ft.dropdown.Option(port) for port in state.available_ports]

    return ft.Container(
        expand=True,
        bgcolor="rgba(0, 0, 0, 0.75)",
        alignment=ft.Alignment.CENTER,
        padding=24,
        on_click=close_modal,
        content=ft.Container(
            width=400,
            bgcolor=SURFACE,
            border_radius=16,
            padding=24,
            border=ft.Border.all(1, SURFACE_CONTAINER_HIGH),
            on_click=lambda _e: None,
            content=ft.Column(
                spacing=16,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=8,
                                controls=[
                                    ft.Icon(ft.Icons.CABLE, color=PRIMARY, size=24),
                                    ft.Text("Arduino Settings", size=18, weight=ft.FontWeight.BOLD, color=ON_SURFACE),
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
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Status:", size=14, color=ON_SURFACE_VARIANT),
                            ft.Text(
                                "Connected" if state.is_arduino_connected else "Disconnected",
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=PRIMARY if state.is_arduino_connected else ERROR,
                            ),
                        ]
                    ),
                    ft.Row(
                        controls=[
                            ft.Dropdown(
                                label="Select COM Port",
                                options=port_options,
                                value=state.arduino_port if state.arduino_port in state.available_ports else None,
                                on_select=on_port_change,
                                expand=True,
                                disabled=state.is_arduino_connected
                            ),
                            ft.IconButton(
                                icon=ft.Icons.REFRESH,
                                tooltip="Refresh Ports",
                                on_click=refresh_ports,
                                disabled=state.is_arduino_connected
                            )
                        ]
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        spacing=10,
                        controls=[
                            ft.Button(
                                "Disconnect",
                                on_click=disconnect_port,
                                style=ft.ButtonStyle(color=ERROR),
                                visible=state.is_arduino_connected,
                            ),
                            ft.Button(
                                "Connect",
                                on_click=connect_port,
                                style=ft.ButtonStyle(bgcolor=PRIMARY, color=SURFACE),
                                visible=not state.is_arduino_connected,
                            ),
                        ]
                    )
                ]
            )
        )
    )
