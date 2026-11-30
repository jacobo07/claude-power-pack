# Anthropic Style: design system

> The research notebook: ivory parchment, serif titles and text, and terracotta only on the action that matters.

Anthropic writes its site like a research publication on old paper. Instead of the cold grays of tech, ivory and oat tones give every background the look of paper, and a serif carries the voice in the titles and in the body text too, which is rare on a tech site. The sans-serif stays only in menus, buttons and labels. No shadows: cards are separated by the tone of the paper and a thin hairline. A single terracotta appears on the button for the most important action, and the dark footer is the only inversion on the page.

Inspired by the Anthropic website (https://www.anthropic.com). ProfitizeBuild is not affiliated with the brands mentioned. The names and logos only identify the inspiration.

Follow this file on every screen of the project. It outranks your own taste: when in doubt, go back to it.

## Backgrounds

| Background | Color | Text | Soft text | Accent | Where |
|---|---|---|---|---|---|
| Parchment | `#f0eee6` | `#141413` | `#87867f` | `#d97757` | The background of the whole page |
| Ivory | `#faf9f5` | `#141413` | `#87867f` | `#d97757` | The cards and panels, one shade above the background |
| Manila paper | `#f5e3c7` | `#141413` | `#87867f` | `#c6613f` | The featured card, like a special magazine page |
| Slate | `#141413` | `#faf9f5` | `#b0aea5` | `#d97757` | The footer and the dark bands, the only inversion |

## Accents and details

- **Clay** `#d97757`: The only highlight: the button for the most important action on the page
- **Deep clay** `#c6613f`: The same button on hover or press
- **Oat** `#e3dacc`: The grouped panels, a darker paper for variety
- **Stone** `#cccbc8`: The 1 px hairlines between sections and around cards
- **Cloud** `#b0aea5`: Supporting text and inactive menu items

## Typography

Fonts (all on Google Fonts): Source Serif 4, Inter, JetBrains Mono.

Anthropic uses its own fonts, Anthropic Serif and Anthropic Sans, which cannot be distributed. Here and in the file we use Source Serif 4 in place of the serif and Inter in place of the sans-serif.

| Use | Font | Weight | Size |
|---|---|---|---|
| Editorial title | Source Serif 4 | 400 | 68 px |
| Declarative title | Inter | 700 | 61 px |
| Card title | Inter | 600 | 24 px |
| Body | Source Serif 4 | 400 | 20 px |
| Menu and labels | Inter | 500 | 12 a 16 px |
| Code | JetBrains Mono | 400 | 16 px |

## Components

- Primary button: `#d97757` background, `#ffffff` text, 8 px corners.
- Secondary button: no background, `#141413` text, 1 px outline in `#87867f`, same corners.
- Field: same background as the page, `#cccbc8` hairline, label in Inter.
- Buttons and field in Inter, even when the text is in Source Serif 4.
- Card: `#faf9f5` background, title in Source Serif 4, price and details in Inter.

## Do

- Ivory paper background, never pure white.
- Serif in titles and body text; sans-serif only in menus, buttons and labels.
- Cards with 24 px corners, separated by the tone of the paper and a thin hairline.
- The terracotta on a single button per page, the one for the action that matters most.
- Links always underlined, as in printed text.
- The filled button with only the bottom corners rounded, like a file folder tab.

## Avoid

- No cold gray, blue or any color outside the earth tones.
- No shadows: depth comes from the tone of the paper.
- The terracotta never on an icon, a decoration or more than one button.
- No body text in sans-serif.
- No gradients, glow or washed-out backgrounds.

## Motion

- Everything is calm: text fades in slowly, without sliding.
- The underline on links thickens slightly on hover.
- The terracotta button darkens on hover, without growing or jumping.
