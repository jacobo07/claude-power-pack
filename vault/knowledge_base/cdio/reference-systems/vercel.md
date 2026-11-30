# Vercel Style: design system

> The terminal printed on paper: black, white and gray, large light titles and small labels in terminal type.

Vercel is almost entirely black and white: an icy white background, near-black text and borders so thin you only notice them up close. The titles are large but light, with the letters and lines tightly set, and the small labels come in all caps in a terminal font, like a stamp. There are no photos or illustrations: depth comes from the shades of gray and a thin hairline around the cards, and the only color is a discreet green on the "✓" of confirmations.

Inspired by the Vercel website (https://vercel.com). ProfitizeBuild is not affiliated with the brands mentioned. The names and logos only identify the inspiration.

Follow this file on every screen of the project. It outranks your own taste: when in doubt, go back to it.

## Backgrounds

| Background | Color | Text | Soft text | Accent | Where |
|---|---|---|---|---|---|
| Ice paper | `#fafafa` | `#171717` | `#4d4d4d` | `#297a3a` | The background of the whole page, with no bands or dividers |
| White card | `#ffffff` | `#171717` | `#666666` | `#297a3a` | The cards and fields, with a thin hairline around them |
| Obsidian | `#171717` | `#ffffff` | `#a8a8a8` | - | An inverted card once in a while, to break the grid |

## Accents and details

- **Obsidian** `#171717`: The titles and the filled button; never pure black in text
- **Graphite** `#4d4d4d`: Body text and the secondary button
- **Hairline** `#ebebeb`: The 1 px borders around cards and buttons
- **Smoke** `#a8a8a8`: The placeholder text in fields and the muted icons
- **Terminal green** `#297a3a`: Only on the "✓" of confirmations and in short words

## Typography

Fonts (all on Google Fonts): Geist, Geist Mono.

Vercel uses Geist, its own font, and Geist Mono for labels. Both are free and openly licensed, so here and in the file we use the real ones.

| Use | Font | Weight | Size |
|---|---|---|---|
| Top title | Geist | 450 | 64 px |
| Section title | Geist | 400 | 30 px |
| Body | Geist | 400 | 16 px |
| Label | Geist Mono | 400 | 11 px |
| Terminal | Geist Mono | 400 | 13 px |

## Components

- Primary button: `#171717` background, `#ffffff` text, 6 px corners.
- Secondary button: no background, `#171717` text, 1 px outline in `#ebebeb`, same corners.
- Field: same background as the page, `#ebebeb` hairline, label in Geist Mono.
- Card: `#fafafa` background, title in Geist, price and details in Geist Mono.

## Do

- Text and main button in the near-black, never pure black.
- 6 px corners on cards and buttons; pills only on the small menu buttons.
- Light, large titles with tightly set letters.
- Labels and details always in terminal type, small and in all caps.
- Cards separated by a thin 1 px hairline, with no shadows.
- Show the product working: a small terminal window is worth more than a photo.

## Avoid

- No color besides the green of confirmations.
- No bold titles.
- No shadows to create depth.
- No photos, illustrations or 3D.
- No big rounded corners on cards.

## Motion

- Quick, discreet changes, with no jumping or springs.
- The terminal text appears line by line, as if it were running.
