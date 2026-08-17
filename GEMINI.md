# EcoVisionPro Coding Standards: Flet Declarative UI & Reactive Architecture

This project strictly follows **Flet Declarative UI** standards (introduced in Flet 1.0 / 0.86+). All developers and AI agents must adhere to the rules below.

---

## 1. Declarative UI First Architecture
- **Pure Expressions of State**: Describe UI as `UI = f(state)`.
- **Functional Components**: All UI components MUST be functions annotated with `@ft.component`.
- **App Mounting**: App bootstrap must use `page.render(App)` (or `page.render_views(App)` for router applications) inside `ft.run(main)`.
- **NO Imperative Mutations**:
  - NEVER call `page.add(...)` or `page.remove(...)`.
  - NEVER call `control.update()` manually.
  - NEVER mutate control tree children imperatively (`controls.append(...)`, `controls.remove(...)`).

---

## 2. State & Hooks Guidelines
- **Local Component State (`ft.use_state`)**:
  Use `val, set_val = ft.use_state(initial_value)` for local component state.
  ```python
  count, set_count = ft.use_state(0)
  ```
- **Observable Shared/Global State (`ft.Observable` / `@ft.observable`)**:
  Define data structures with `@dataclass` and `@ft.observable` decorator.
  ```python
  from dataclasses import dataclass
  import flet as ft

  @dataclass
  @ft.observable
  class AppState:
      search_query: str = ""
      is_loading: bool = False
  ```
- **Side Effects (`ft.use_effect`)**:
  Handle asynchronous data fetching, timers, or event listeners inside `ft.use_effect`.
  ```python
  def effect():
      # effect logic
      return lambda: None # optional cleanup function
  ft.use_effect(effect, [dependency])
  ```
- **Memoization (`ft.use_memo`)**:
  Cache expensive calculations using `ft.use_memo`.
  ```python
  filtered_items = ft.use_memo(lambda: [x for x in items if query in x], [query, items])
  ```

---

## 3. Latest Flet API Casing & Type Rules
- Use capitalized types and enum namespaces for all styling properties:
  - `ft.Border` (e.g., `ft.Border.all(1, ft.Colors.BLACK)`)
  - `ft.Alignment` (e.g., `ft.Alignment.CENTER`)
  - `ft.Colors` (e.g., `ft.Colors.PRIMARY`)
  - `ft.Padding`, `ft.Margin`

---

## 4. Declarative Routing Guidelines (`ft.Router` & `ft.Route`)

### Core Rules
- Multi-page / multi-view navigation MUST use `ft.Router` with `ft.Route` definitions.
- App bootstrap with Router MUST use `page.render_views(App)` inside `ft.run()`.
- Navigate using `ft.context.page.navigate("/target-path")` or `page.navigate("/target-path")`.
- Components returned by `ft.Route` can return `ft.View(...)` directly or standard controls (`ft.Column`, `ft.Container`).
- Root view SHOULD specify `can_pop=False` to prevent back navigation past root.

### Routing Hooks Reference
- `params = ft.use_route_params()`: Access dynamic path parameters (`:id`, `:name`).
- `outlet = ft.use_route_outlet()`: Render child route component inside shared layout wrappers.
- `data = ft.use_route_loader_data()`: Access data returned by route `loader` functions.
- `view_path = ft.use_view_path()`: Access current accumulated view path string.
- `active = ft.is_route_active("/path")`: Check if a route/path is currently active for nav highlighting.

### Router Capabilities
- **Loaders**: Pass `loader=my_loader_fn` on `ft.Route` to fetch data asynchronously before view mounting.
- **Modal Routes**: Pass `modal=True` on `ft.Route` for fullscreen overlay dialogs without unmounting lower stack views.
- **Recursive Routes**: Pass `recursive=True` on `ft.Route` for tree-structured URLs with unbounded depth (e.g., folder tree).

---

## 5. Standard Application Templates

### A. Declarative Component Template
```python
import flet as ft
from dataclasses import dataclass

@dataclass
@ft.observable
class CounterState:
    count: int = 0

@ft.component
def CounterView():
    state, _ = ft.use_state(CounterState())

    return ft.Column(
        controls=[
            ft.Text(f"Counter: {state.count}", size=30),
            ft.Row(
                controls=[
                    ft.Button("Add", on_click=lambda: setattr(state, "count", state.count + 1)),
                    ft.Button("Reset", on_click=lambda: setattr(state, "count", 0)),
                ],
                alignment=ft.Alignment.CENTER,
            )
        ],
        alignment=ft.Alignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

@ft.component
def App():
    return ft.SafeArea(
        expand=True,
        content=ft.Container(
            content=CounterView(),
            alignment=ft.Alignment.CENTER,
        ),
    )

def main(page: ft.Page):
    page.render(App)

if __name__ == "__main__":
    ft.run(main)
```

### B. Declarative Router Template
```python
import flet as ft

@ft.component
def Home():
    return ft.View(
        route="/",
        can_pop=False,
        appbar=ft.AppBar(title=ft.Text("Home")),
        controls=[
            ft.Text("Home Page", size=24),
            ft.Button(
                "Go to Product #42",
                on_click=lambda: ft.context.page.navigate("/product/42"),
            ),
        ],
    )

@ft.component
def ProductDetails():
    params = ft.use_route_params()
    product_id = params.get("pid", "Unknown")

    return ft.View(
        route=f"/product/{product_id}",
        appbar=ft.AppBar(title=ft.Text("Product Details")),
        controls=[
            ft.Text(f"Product ID: {product_id}", size=24),
            ft.Button(
                "Back to Home",
                on_click=lambda: ft.context.page.navigate("/"),
            ),
        ],
    )

@ft.component
def RouterApp():
    return ft.Router(
        routes=[
            ft.Route(index=True, component=Home),
            ft.Route(path="product/:pid", component=ProductDetails),
        ],
        manage_views=True,
    )

def main(page: ft.Page):
    page.render_views(RouterApp)

if __name__ == "__main__":
    ft.run(main)
```
