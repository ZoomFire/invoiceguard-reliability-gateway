# InvoiceGuard design system

## Identity

InvoiceGuard uses a quiet evergreen and warm neutral palette. The original shield/check mark points to request integrity and traceability. Manrope sets display hierarchy; DM Sans handles interface text. Surface, border, and semantic color tokens live in `web/src/styles.css`.

## Components and rhythm

The public and workspace shells share the same brand, compact controls, semantic status pills, and green primary action. Public pages use a centered 1160–1280px content column; data workspace pages favor tables, entity details, and explicit operational actions. The default control corner radius is 6–10px. Spacing grows in multiples of 4px.

## Themes and motion

Light and dark themes have separate surface, border, text, and semantic tokens. Theme choice is in-memory for the current page session. Motion is limited to flow cues and feedback; `prefers-reduced-motion` turns animation off. Illustrative diagrams are labeled and are never presented as real traffic.

## Status colors

Green marks accepted/completed states, blue marks queued/active states, amber marks uncertainty/manual review, and red marks rejection/failure. Status labels include text; color is supplemental.

## Assets

The brand mark is an original local SVG favicon. Product diagrams are built from HTML/SVG-compatible UI primitives; there are no stock customer logos, fake testimonials, or claimed usage statistics.
