---
name: "Quiet Monochrome Editorial"
description: "Minimalist editorial and functional monochrome design system for dennymario.my.id, uniting a dark-and-light public portfolio with a crisp light-mode admin CMS."
---

## Overview

Quiet Monochrome Editorial serves **Denny Mario** (`dennymario.my.id`) across two complementary interfaces: a typography-driven public portfolio that alternates between deep charcoal (`#171717`) and warm off-white (`#F5F5F5`) editorial bands, and a practical, light-mode private admin dashboard (`#FFFFFF` / `#F5F5F5` with a `#171717` sidebar).

The visual personality is **minimalist, timeless, personal, and editorial**—modern without feeling futuristic, and structured without generic SaaS clutter. Generous whitespace, razor-sharp 1px dividers, and restrained typography carry the hierarchy.

### Do's and Don'ts
- **Do** use crisp 1px borders (`#E5E5E5` / `#D9D9D9` on light, `#292929` on dark), generous whitespace, and clear typographic contrast.
- **Do** pair `Manrope` for display/headings, `Inter` for body copy, and `JetBrains Mono` for technical metadata, slugs, years, reading times, and table figures.
- **Do** keep corner radii restrained (`0px` to `4px` on editorial cards and admin panels, `9999px` only for small status pills or avatar frames where appropriate).
- **Don't** use purple or colorful gradients, neon colors, glassmorphism (`backdrop-blur`), heavy drop shadows, excessive rounded cards, or decorative `01 / 02 / 03` badges.
- **Don't** turn the public portfolio into a dashboard or the admin dashboard into a marketing page.

## Colors

The palette is strictly monochrome, anchored by the user's specified tones (`#171717`, `#292929`, `#777777`, `#D9D9D9`, `#E5E5E5`, `#F5F5F5`, `#FFFFFF`), supported by accessible neutral text tones (`#5E5E5E` on light, `#ADABAA` on dark) and restrained semantic status colors (`success`, `warning`, `error`) reserved exclusively for admin status indicators and alerts.

```yaml
colors:
  primary-dark: "#171717"
  secondary-dark: "#292929"
  medium-gray: "#777777"
  light-gray: "#D9D9D9"
  border-gray: "#E5E5E5"
  off-white: "#F5F5F5"
  pure-white: "#FFFFFF"
  success: "#15803D"
  on-success: "#FFFFFF"
  success-container: "#C5FFCA"
  on-success-container: "#00210A"
  warning: "#B45309"
  on-warning: "#FFFFFF"
  warning-container: "#FFDBCA"
  on-warning-container: "#331200"
  error: "#B91C1C"
  on-error: "#FFFFFF"
  error-container: "#FFDAD6"
  on-error-container: "#410002"
  light:
    primary: "#171717"
    on-primary: "#FFFFFF"
    secondary: "#292929"
    on-secondary: "#FFFFFF"
    surface: "#FFFFFF"
    surface-alt: "#F5F5F5"
    surface-container: "#F5F5F5"
    on-surface: "#171717"
    on-surface-muted: "#5E5E5E"
    outline: "#D9D9D9"
    outline-subtle: "#E5E5E5"
  dark:
    primary: "#FFFFFF"
    on-primary: "#171717"
    secondary: "#292929"
    on-secondary: "#F5F5F5"
    surface: "#171717"
    surface-alt: "#292929"
    surface-container: "#292929"
    on-surface: "#FFFFFF"
    on-surface-muted: "#ADABAA"
    outline: "#292929"
    outline-subtle: "#474746"
```

## Typography

A three-role typographic system creates unmistakable editorial hierarchy: **Manrope** for display and section headings, **Inter** for UI controls and long-form reading, and **JetBrains Mono** for years, slugs, reading times, technology tags, and tabular metrics.

```yaml
typography:
  display-lg:
    fontFamily: "Manrope"
    fontSize: 64px
    fontWeight: 600
    lineHeight: 70px
    letterSpacing: -1.5px
  display-lg-mobile:
    fontFamily: "Manrope"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 38px
    letterSpacing: -0.75px
  display-md:
    fontFamily: "Manrope"
    fontSize: 44px
    fontWeight: 600
    lineHeight: 50px
    letterSpacing: -1px
  display-md-mobile:
    fontFamily: "Manrope"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Manrope"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 38px
    letterSpacing: -0.5px
  headline-md:
    fontFamily: "Manrope"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 30px
    letterSpacing: -0.25px
  headline-sm:
    fontFamily: "Manrope"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.2px
  title-lg:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 500
    lineHeight: 26px
    letterSpacing: 0px
  title-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 500
    lineHeight: 24px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 28px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0.2px
```

## Layout & Spacing

The public portfolio uses a **Fixed-Max-Width Editorial Grid** (`max-w-6xl`, 1152px, with a 68ch reading column for articles) and generous vertical section rhythm. The private admin dashboard uses a **Fixed Sidebar + Fluid Workspace** (`240px` `#171717` sidebar on desktop, collapsible drawer on tablet/mobile) with a compact 4px/8px spacing scale.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section-sm: 48px
  section-lg: 96px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy is established purely through **tonal surface contrast and hairline 1px borders**—never drop shadows or blur effects. On the public site, alternating `#171717` and `#F5F5F5` bands separate major sections. On the admin dashboard, `#FFFFFF` panels sit on a `#F5F5F5` canvas with `1px solid #E5E5E5` borders.

## Shapes

Sharp, architectural corners reinforce the editorial print sensibility. Containers and buttons use subtle `2px` to `4px` radii—never pill-shaped cards or soft rounded blobs.

```yaml
rounded:
  none: 0px
  sm: 2px
  DEFAULT: 4px
  md: 6px
  full: 9999px
```

## Motion & Micro-interaction

Motion is crisp, immediate, and restrained—restricted to opacity, color, and subtle 1px border transitions. No looping animations, no parallax gimmicks, and full respect for `prefers-reduced-motion`.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone of voice:** Direct, thoughtful, understated, and personal. Write like an engineer and educator who cares about craft—avoid marketing buzzwords ("Elevate", "Reimagine", "Seamless").
- **Capitalisation:** Title case for major page headings and navigation items; sentence case for descriptions, form labels, and table headers.
- **Action labels:** Concrete verb phrases (`Explore My Work`, `Save Changes`, `Publish Post`, `Copy URL`, `Delete Project`).
- **Metadata & dates:** ISO or clean editorial dates (`Dec 15, 2026` or `2026.12.15`) and `JetBrains Mono` with `tabular-nums` for years, reading times (`6 min read`), and counts.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
