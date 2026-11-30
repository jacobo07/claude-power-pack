# Apple Style: design system

> The white gallery: the product at the center, compact black typography, and a single blue for links and buttons.

Apple treats the page like a gallery: a huge product photo takes the center, and compact black typography gives every sentence an almost editorial weight. Sections alternate between white and a very light gray, with no shadows or gradients; rounded corners on the photos soften the layout without turning it into a wall of cards. A single saturated blue appears only on links and buy buttons.

Inspired by the Apple website (https://www.apple.com). ProfitizeBuild is not affiliated with the brands mentioned. The names and logos only identify the inspiration.

Follow this file on every screen of the project. It outranks your own taste: when in doubt, go back to it.

## Backgrounds

| Background | Color | Text | Soft text | Accent | Where |
|---|---|---|---|---|---|
| Gallery white | `#ffffff` | `#1d1d1f` | `#6e6e73` | `#0066cc` | The page background and the product sections |
| Mist | `#f5f5f7` | `#1d1d1f` | `#6e6e73` | `#0066cc` | The alternating bands and the footer |
| Dark showcase | `#000000` | `#f5f5f7` | `#86868b` | `#2997ff` | The highlight sections, with the product in the dark |

## Accents and details

- **Link blue** `#0066cc`: The links inside the text
- **Buy blue** `#0071e3`: The filled buttons: Buy, Learn more
- **Hairline** `#d2d2d7`: The 1 px dividers and outlines

## Typography

Fonts (all on Google Fonts): Inter.

Apple uses SF Pro, which is theirs and cannot be distributed. Here and in the file we use Inter, the closest free font.

| Use | Font | Weight | Size |
|---|---|---|---|
| Product title | Inter | 600 | clamp(48px, 6vw, 96px) |
| Section title | Inter | 600 | 48 px |
| Subtitle | Inter | 500 | 28 px |
| Body | Inter | 400 | 17 px |
| Caption | Inter | 400 | 12 px |

## Components

- Primary button: `#0071e3` background, `#ffffff` text, pill-shaped corners.
- Secondary button: no background, `#0071e3` text, 1 px outline in `#0071e3`, same corners.
- Field: same background as the page, `#d2d2d7` hairline, label in Inter.
- Card: `#f5f5f7` background, title in Inter, price and details in Inter.

## Do

- The product at the center, in a large photo, with plenty of white around it.
- Short black titles, with the letters tightened slightly.
- One blue only, for links and buttons; everything else in black and gray.
- Alternating white and light gray sections to separate topics.
- Rounded corners on photos and cards, with no outline.

## Avoid

- No shadows, gradients or thick borders on cards.
- No second accent color.
- No long blocks of text: one sentence per idea.
- No decorative icons around the product.

## Motion

- The product slides in slowly as you scroll, without jumping.
- Text fades in briefly, from the bottom up.
