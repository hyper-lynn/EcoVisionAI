import flet as ft
from views.splash_view import SplashView
from views.monitor_view import MonitorView


@ft.component
def AppRouter():
    return ft.Router(
        routes=[
            ft.Route(index=True, component=SplashView),
            ft.Route(path="monitor", component=MonitorView),
        ],
        manage_views=True,
    )


def main(page: ft.Page):
    page.title = "EcoVision AI - Monitor"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.spacing = 0
    page.render_views(AppRouter)


if __name__ == "__main__":
    ft.run(main)
