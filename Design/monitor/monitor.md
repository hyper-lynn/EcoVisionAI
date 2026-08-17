---
name: Synthesized Ecology
colors:
  surface: '#f7f9fb'
  surface-dim: '#d8dadc'
  surface-bright: '#f7f9fb'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f2f4f6'
  surface-container: '#eceef0'
  surface-container-high: '#e6e8ea'
  surface-container-highest: '#e0e3e5'
  on-surface: '#191c1e'
  on-surface-variant: '#3c4a42'
  inverse-surface: '#2d3133'
  inverse-on-surface: '#eff1f3'
  outline: '#6c7a71'
  outline-variant: '#bbcabf'
  surface-tint: '#006c49'
  primary: '#006c49'
  on-primary: '#ffffff'
  primary-container: '#10b981'
  on-primary-container: '#00422b'
  inverse-primary: '#4edea3'
  secondary: '#0058be'
  on-secondary: '#ffffff'
  secondary-container: '#2170e4'
  on-secondary-container: '#fefcff'
  tertiary: '#565e74'
  on-tertiary: '#ffffff'
  tertiary-container: '#9ba2bb'
  on-tertiary-container: '#31394d'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#6ffbbe'
  primary-fixed-dim: '#4edea3'
  on-primary-fixed: '#002113'
  on-primary-fixed-variant: '#005236'
  secondary-fixed: '#d8e2ff'
  secondary-fixed-dim: '#adc6ff'
  on-secondary-fixed: '#001a42'
  on-secondary-fixed-variant: '#004395'
  tertiary-fixed: '#dae2fd'
  tertiary-fixed-dim: '#bec6e0'
  on-tertiary-fixed: '#131b2e'
  on-tertiary-fixed-variant: '#3f465c'
  background: '#f7f9fb'
  on-background: '#191c1e'
  surface-variant: '#e0e3e5'
typography:
  display-lg:
    fontFamily: Inter
    fontSize: 48px
    fontWeight: '700'
    lineHeight: 56px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.01em
  headline-lg-mobile:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  headline-md:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  label-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 20px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  base: 8px
  container-padding: 24px
  gutter: 16px
  section-gap: 40px
---

## Brand & Style

This design system is built upon a **Corporate Modern** foundation infused with **Minimalist** principles. It targets facility managers and environmental officers who require a high-utility interface that remains calm under the pressure of real-time data streams. 

The aesthetic is characterized by expansive white space, a structured information hierarchy, and high-clarity iconography. It avoids unnecessary decoration to ensure that AI-detected anomalies are immediately visible. The emotional response is one of control, precision, and environmental stewardship, merging "green" sensibilities with "tech" reliability.

## Colors

The palette is strategically divided into functional roles:
- **Eco Green (Primary):** Used for success states, optimal waste levels, and primary calls to action. It represents environmental health.
- **Tech Blue (Secondary):** Reserved exclusively for AI-related features, such as bounding boxes in camera feeds, "AI Active" indicators, and data processing animations.
- **Deep Slate (Tertiary):** Used for high-contrast text and primary navigation elements to ensure grounding and authority.
- **Clean White & Slate 50 (Neutral):** Provides the clinical, organized background necessary for a professional monitoring tool.

Status-specific colors include **Amber (#F59E0B)** for capacity warnings and **Rose (#E11D48)** for contamination alerts or sensor failures.

## Typography

This design system utilizes **Inter** for its exceptional legibility in data-dense environments. 

- **Headlines:** Use Semi-Bold (600) or Bold (700) weight with slight negative letter-spacing to create a compact, authoritative feel.
- **Data Points:** For numerical values in monitoring dashboards, use `headline-md` to ensure they are the first thing a user sees.
- **Labels:** Small labels (`label-sm`) should use a medium weight and uppercase styling when used for category headers or status badges to differentiate them from body text.

## Layout & Spacing

The layout follows a **Fixed Grid** model for desktop (12 columns, 1200px max-width) and a **Fluid Grid** for mobile devices (4 columns). 

- **Dashboards:** Utilize a "Card-on-Canvas" approach where the background is a subtle grey (`Slate 50`) and individual monitoring modules reside on white cards.
- **Camera Feeds:** Aspect ratios should be locked to 16:9. In multi-camera views, use a 2x2 or 3x3 grid with `gutter` spacing.
- **Margins:** Always maintain a `container-padding` of 24px on the outer edges of the viewport to prevent the UI from feeling cramped.

## Elevation & Depth

This design system uses **Tonal Layers** combined with **Ambient Shadows** to create a clear sense of hierarchy.

- **Level 0 (Background):** `Neutral Hex`. This is the canvas.
- **Level 1 (Cards):** White surface with a 1px border of `Slate 200` and a very soft, diffused shadow (Y: 2px, Blur: 8px, Opacity: 4%). This is for standard data modules.
- **Level 2 (Modals/Popovers):** Higher elevation shadow (Y: 10px, Blur: 20px, Opacity: 10%) to draw focus for critical alerts or configuration settings.
- **Glassmorphism:** Use sparingly for video overlays. Camera status badges (e.g., "Recording") should use a 20% opacity blur background to remain legible over moving video feeds.

## Shapes

The shape language is **Rounded**, reflecting a modern and approachable "smart" product. 

- **Standard Elements:** Buttons, input fields, and small cards use `0.5rem` (8px).
- **Large Containers:** Dashboard widgets and camera feed containers use `1rem` (16px).
- **Status Pills:** Small indicators for "AI Detecting" use a full pill shape (999px) to distinguish them from actionable buttons.

## Components

### Buttons & Inputs
- **Primary Button:** Solid `Eco Green` with white text. 
- **AI Action Button:** Solid `Tech Blue` with white text, used for "Run Analysis" or "Review AI Detections."
- **Input Fields:** White background, 1px `Slate 300` border, transitions to `Tech Blue` border on focus.

### Status Badges
- **AI Detecting:** A Tech Blue pill with a small pulsing dot animation to indicate real-time processing.
- **Recording:** A soft red pill with a steady red dot.
- **Capacity:** A progress bar component within cards using `Eco Green` for <80%, `Amber` for 80-95%, and `Rose` for >95%.

### Camera Feeds
- **Bounding Boxes:** Thin (2px) `Tech Blue` strokes around detected objects with a small label attached to the top-left of the box.
- **Overlay:** A top-bar gradient (dark to transparent) to ensure "Live" and "Timestamp" metadata is visible against light-colored waste.

### Data Visualizations
- **Trend Lines:** Use smooth curves (Bézier) rather than jagged lines to emphasize the "Intelligence" of the data. 
- **Tooltips:** Use the Level 2 Elevation style with `Inter Semi-Bold` for the primary value.