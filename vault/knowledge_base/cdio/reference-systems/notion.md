# Notion Style: design system

> The warm paper notebook: cream background, white cards with a thin hairline, and bright colors only on pills and highlight blocks.

Notion feels like a well-used notebook in the afternoon light: the background is a warm white, almost cream, and white cards sit on top with a thin hairline, no shadows. The titles are large, sans-serif and tightly set, and a serif shows up now and then in an opening sentence, with a magazine voice. Color comes in as punctuation: a single blue on the main button, a peach or yellow pill around one word of the title, and whole blocks painted yellow, coral, sky blue or midnight blue, like sticky notes.

Inspired by the Notion website (https://www.notion.com). ProfitizeBuild is not affiliated with the brands mentioned. The names and logos only identify the inspiration.

Follow this file on every screen of the project. It outranks your own taste: when in doubt, go back to it.

## Backgrounds

| Background | Color | Text | Soft text | Accent | Where |
|---|---|---|---|---|---|
| Warm paper | `#f6f5f4` | `#000000` | `#615d59` | `#0075de` | The background of the whole page, from top to bottom |
| White card | `#ffffff` | `#000000` | `#696969` | `#0075de` | The cards, which sit on the paper with a thin hairline |
| Sticky-note yellow | `#ffb110` | `#000000` | `#111111` | - | The highlight blocks, with the product inside |
| Midnight blue | `#02093a` | `#ffffff` | `#e6f3fe` | `#ffb110` | A dark block once in a while, like an island |

## Accents and details

- **Notion blue** `#0075de`: The only filled button on each screen
- **Light blue** `#e6f3fe`: The background of the secondary button, with blue text
- **Peach** `#f6d5b8`: The pill around one word of the title
- **Coral** `#f64932`: Highlight blocks and decorations, alternating with the yellow
- **Sky blue** `#62aef0`: Light blocks and the hand-drawn decorations

## Typography

Fonts (all on Google Fonts): Inter, Source Serif 4.

Notion uses NotionInter, its own version of Inter, and Lyon Text in the opening sentences, which is a commercial font. Here and in the file we use Inter and Source Serif 4, the closest free fonts.

| Use | Font | Weight | Size |
|---|---|---|---|
| Top title | Inter | 700 | clamp(54px, 6.5vw, 96px) |
| Section title | Inter | 600 | 54 px |
| Opening sentence | Source Serif 4 | 400 | 18 px |
| Card title | Inter | 700 | 22 px |
| Body | Inter | 400 | 16 px |
| Caption | Inter | 500 | 12 px |

## Components

- Primary button: `#0075de` background, `#ffffff` text, 8 px corners.
- Secondary button: `#e6f3fe` background, `#0075de` text, same corners.
- Field: same background as the page, `rgba(0, 0, 0, 0.08)` hairline, label in Inter.
- Card: `#f6f5f4` background, title in Inter, price and details in Inter.

## Do

- Warm paper background on the page and white cards on top, never the other way around.
- One blue only, on the main button of each screen; everything else in text or the light blue.
- Large titles with tightly set letters; body text at normal spacing.
- Cards with a thin hairline and 12 px corners; buttons with 8 px corners.
- One word of the title inside a colored pill, to catch the eye.
- Highlight blocks painted yellow, coral, sky blue or midnight blue, one at a time.

## Avoid

- No pure white page background: the cream is the mark of the style.
- No shadows on content cards.
- No second colored button on the same screen.
- No gradients: flat colors only.
- The serif only in opening sentences, never in menus or buttons.

## Motion

- Hover states change smoothly, in 200 ms.
- The little characters and decorations at the top enter with a small spring hop.
