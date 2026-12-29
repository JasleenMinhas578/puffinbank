---
name: PuffinBank
description: A fictional demo bank that wears its bird. Black back, white front, and a three-band beak.
colors:
  black: "#111315"
  on-black: "#ffffff"
  on-black-muted: "#c5cbd1"
  ground: "#f3f5f6"
  surface: "#ffffff"
  rule: "#dde2e6"
  rule-strong: "#7d8790"
  ink: "#111315"
  ink-muted: "#4d565e"
  accent: "#f2542d"
  accent-hover: "#e0431d"
  on-accent: "#111315"
  beak-yellow: "#f6b93b"
  beak-slate: "#8fb1c9"
  held: "#7a4a00"
  held-tint: "#fdf3d9"
  completed: "#17663f"
  rejected: "#a5281f"
  rejected-tint: "#fbebe8"
  frozen: "#2f5673"
typography:
  display:
    fontFamily: "Bricolage Grotesque, Helvetica Neue, Arial, sans-serif"
    fontSize: "clamp(2.5rem, 1.2rem + 5.2vw, 5.5rem)"
    fontWeight: 800
    lineHeight: 0.98
    letterSpacing: "-0.035em"
  headline:
    fontFamily: "Bricolage Grotesque, Helvetica Neue, Arial, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 800
    lineHeight: 1.15
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Bricolage Grotesque, Helvetica Neue, Arial, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  control:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Arial, sans-serif"
    fontSize: "1rem"
    fontWeight: 700
    lineHeight: 1.5
  label:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 600
    lineHeight: 1.5
  status:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: 1.5
  amount:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Arial, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 600
    lineHeight: 1.5
    fontFeature: "tnum"
  mono:
    fontFamily: "Source Code Pro, SF Mono, Menlo, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  base: "0.5rem"
  large: "0.875rem"
  pill: "999px"
spacing:
  space-1: "0.25rem"
  space-2: "0.5rem"
  space-3: "0.75rem"
  space-4: "1rem"
  space-5: "1.5rem"
  space-6: "2rem"
  space-7: "3rem"
  space-8: "5rem"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    typography: "{typography.control}"
    rounded: "{rounded.pill}"
    padding: "0.5rem 1.5rem"
    height: "2.75rem"
  button-primary-hover:
    backgroundColor: "{colors.accent-hover}"
    textColor: "{colors.on-accent}"
  button-quiet:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.control}"
    rounded: "{rounded.pill}"
    padding: "0.25rem 0.75rem"
    height: "2.25rem"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "0.5rem 0.75rem"
    height: "2.75rem"
  input-amount:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.amount}"
    rounded: "{rounded.base}"
    padding: "0.5rem 0.75rem"
  top-bar:
    backgroundColor: "{colors.black}"
    textColor: "{colors.on-black}"
    height: "4rem"
  nav-link:
    textColor: "{colors.on-black-muted}"
    rounded: "{rounded.pill}"
    padding: "0.5rem 0.75rem"
  nav-link-current:
    backgroundColor: "{colors.on-black}"
    textColor: "{colors.black}"
    rounded: "{rounded.pill}"
    padding: "0.5rem 0.75rem"
  table-head:
    backgroundColor: "{colors.black}"
    textColor: "{colors.on-black}"
    typography: "{typography.label}"
    padding: "0.75rem 1rem"
  table-cell:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    padding: "0.75rem 1rem"
  panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.large}"
    padding: "1.5rem"
  status-label:
    typography: "{typography.status}"
  message-held:
    backgroundColor: "{colors.held-tint}"
    textColor: "{colors.held}"
    rounded: "{rounded.base}"
    padding: "0.75rem 1rem"
  message-error:
    backgroundColor: "{colors.rejected-tint}"
    textColor: "{colors.rejected}"
    rounded: "{rounded.base}"
    padding: "0.75rem 1rem"
---

# Design System: PuffinBank

## Overview

**Creative North Star: "The Bank Wears Its Bird"**

PuffinBank takes its whole look from a puffin. The bird has a blue-black back, a white front, and a beak with three colour bands. The app does the same: black fields hold the top bar, the landing hero and every table head; white surfaces hold the rows, forms and conversations people work in; and the beak's orange, yellow and slate are the only bright colours. The page behind everything is a pale sea grey, so the white working surfaces stand out without any shadow.

The signed-in app is a tool for reading dense data all day: tables first, one form beside them, plain words on every button. The landing page is louder, with a very large headline on black and a beak-shaped wedge of three bands entering from the right, but it is built from the same parts. The system refuses the navy-and-blue fintech page with a screenshot hero. It also has no gradients, no glass or glow, no decorative blobs, no cards inside cards, and no emoji used as icons.

Motion is small. State changes take 160ms. One longer entrance (700ms) exists, for the three beak bands on the landing page, and it plays once. All motion is switched off when the visitor asks for reduced motion.

**Key Characteristics:**
- Black fields and white working surfaces, on a pale grey page.
- Orange is the one accent, and it means "this is the main action".
- A three-band beak mark (orange, yellow, slate) is the brand.
- Heavy, friendly headings over plain, very readable text with lined-up digits.
- Pills for anything you press; gently rounded boxes for anything you read or fill in.
- Flat. No shadows anywhere. Lines and tone do the work.
- Status is always an icon, a word and a colour together.

## Colors

A near-monochrome palette of blue-black, white and sea grey, with the three beak colours as the only chroma and a small set of dark status colours.

### Primary
- **Beak Orange** (`accent`, #f2542d): the fill of every primary button ("Send $50.00", "Approve transfer", "Log in to the demo"). It is also the first and widest band of the beak mark, and the text selection colour. Text on it is always Back Black (`on-accent`), never white.
- **Beak Orange, pressed in** (`accent-hover`, #e0431d): the primary button's hover fill and border.

### Secondary
- **Beak Yellow** (`beak-yellow`, #f6b93b): the middle band of the beak mark. On the landing page it is also the second hero band and the marker above the policy answers feature. Nowhere else.

### Tertiary
- **Beak Slate** (`beak-slate`, #8fb1c9): the last band of the beak mark. On the landing page it is also the third hero band and the marker above the assistant feature. Nowhere else.

### Neutral
- **Back Black** (`black`, `ink`, #111315): a blue-tinted black. As a field it fills the top bar, the landing hero, the closing band and every table head. As ink it is all main text, the 1.5px outline around working surfaces, and the focus ring.
- **Front White** (`surface`, `on-black`, #ffffff): tables, forms, conversation logs and input fields. Also all text on black fields, and the pill behind the current page in the navigation.
- **Sea Grey Ground** (`ground`, #f3f5f6): the page background.
- **Row Line** (`rule`, #dde2e6): the 1px line between table rows, list steps and conversation turns. Also the fill of loading skeleton bars.
- **Field Edge** (`rule-strong`, #7d8790): the 1px border of inputs and quiet buttons. It keeps 3:1 contrast against white so a field's edge is visible.
- **Quiet Ink** (`ink-muted`, #4d565e): hints, secondary cell text, placeholders, empty-state text, and the "pending" and "being built" status colour.
- **Quiet White** (`on-black-muted`, #c5cbd1): supporting text and unselected navigation links on black fields, and the outline of the demo notice.

### Status
Status colours are dark enough to be read as text on white, and each one always arrives with its own icon and word.
- **Held Amber** (`held`, #7a4a00) on **Held Tint** (`held-tint`, #fdf3d9): a transfer waiting for a person. The tint fills the whole table row and the "held" message.
- **Completed Green** (`completed`, #17663f): completed transfers, active accounts, and money coming in.
- **Rejected Red** (`rejected`, #a5281f) on **Rejected Tint** (`rejected-tint`, #fbebe8): rejected transfers. The same red and tint are used for form errors and error messages (the code names them `error` and `error-tint`).
- **Frozen Blue** (`frozen`, #2f5673): frozen accounts and cards.

### Named Rules
**The One Beak Rule.** Orange is the only accent on a control, and only the primary action gets it. Yellow and slate are never used on controls, text or status. They appear only in the three-band beak mark and in the landing page's feature bands and markers.

**The Black Back, White Front Rule.** Black is for fields that frame (top bar, hero, table heads, closing band). White is for surfaces people work on. Do not put a form or a data row on black, and do not tint a working surface any colour except a status tint.

**The One File Rule.** Every colour, size and space is a named token in `frontend/styles/tokens.css`. A new value is added there first, then used by name.

## Typography

**Display Font:** Bricolage Grotesque (with Helvetica Neue, Arial, sans-serif)
**Body Font:** Hanken Grotesk (with Helvetica Neue, Arial, sans-serif)
**Label/Mono Font:** Source Code Pro (with SF Mono, Menlo, monospace)

**Character:** A heavy, friendly grotesk for headings, set tight, over a plain grotesk that stays easy to read at small sizes in dense tables. The mono face is kept for strings where each character must be unmistakable. All three are loaded at build time and served from the app's own domain.

### Hierarchy
- **Display** (800, fluid from 2.5rem to 5.5rem, line height 0.98, tracking -0.035em): the landing page headline only, in white on black.
- **Headline** (800, 1.75rem, line height 1.15, tracking -0.02em): one per page, the page's name ("Your accounts", "Fraud review").
- **Title** (700, 1.25rem, line height 1.15, tracking -0.01em): section headings and the heading inside a form panel. The wordmark uses this size at weight 800.
- **Body** (400, 0.9375rem, line height 1.5): table data and running text. Paragraphs stop at 70ch. Weight 600 marks the figure that matters in a row; weight 700 marks row headers.
- **Control** (700, 1rem): button text. Input text is the same size at weight 400.
- **Caption** (700, 1rem, body font): the plain bold line that names a table ("Savings account PB10000233 · newest first").
- **Status** (600, 0.875rem): status labels. Hints, field labels and error text use the same size.
- **Label** (600, 0.8125rem, sentence case, no extra tracking): column headers in white on black, and the demo notice.
- **Amount** (600, 1.75rem, right-aligned): the figure typed into the amount box.
- **Mono** (400, 0.875rem): account numbers, card endings and transfer references.

### Named Rules
**The Money Column Rule.** Money is right-aligned, in tabular figures, with a dollar sign and always two decimals. Money leaving is marked with a real minus sign; money arriving is marked with a plus sign and Completed Green. A rejected amount is struck through in Quiet Ink. Tabular figures are switched on for the whole page, so every column of digits lines up.

**The Unmistakable Characters Rule.** Account numbers, card endings and references are always set in the mono face. Nothing else is.

**The Sentence Case Rule.** Headings, column headers, labels and buttons are written in sentence case. There is no uppercase or letter-spaced label style in this system.

## Layout

Pages sit in one centred column up to 80rem wide with 2rem of padding. The black fields (top bar, hero, closing band) run the full width of the window while their contents keep to the same 80rem column.

The main working layout is a split: data on the left in a flexible column, and one fixed 25rem form column on the right. The login page mirrors it, with the form first. Landing page features use two columns, with the claim on the left and the evidence (a numbered list or a table) on the right, each separated by a 1.5px black line.

Spacing is a 4px scale from 0.25rem to 5rem. Table cells use 0.75rem by 1rem. Stacked form fields are 1rem apart. Sections are 3rem apart. Controls are 2.75rem (44px) tall so they are comfortable to tap; small buttons inside table rows are 2.25rem.

There is one breakpoint, at 60rem. Below it every two-column layout becomes one column, page padding drops to 1rem, the least important table columns are hidden, and prose tables turn each row into a stacked block. Data tables scroll sideways inside their own frame instead of breaking the page.

## Elevation & Depth

The system is flat. There are no shadows, no blur and no overlapping layers. Depth comes from three things: black fields against the pale ground, white surfaces against the pale ground, and a 1.5px Back Black outline around each working surface. A light status tint across a whole table row is the only other tonal layer.

### Named Rules
**The No Shadow Rule.** Nothing casts a shadow, at rest or on hover. If something needs to stand out, give it the black outline, a black field, or more space.

**The One Card Deep Rule.** A framed white surface never sits inside another framed white surface. A page is not wrapped in a card by default; tables and forms are the only frames.

## Shapes

The form language is "rounded like the bird". Anything you press is a full pill (999px): buttons, navigation links, the demo notice, step numbers, skeleton bars. Anything you fill in or read as a short message has gently rounded corners (0.5rem): inputs and messages. Working surfaces have softer corners (0.875rem): table frames, form panels, numbered lists and conversation logs.

Borders come in two weights. A 1.5px Back Black outline frames each working surface, and separates landing features. A 1px Row Line divides what is inside. Inputs use a 1px Field Edge border; the amount box uses a 2px Back Black border.

The beak mark is the one piece of geometry that is not a rectangle or a pill. As a line it is a 6px strip of three bands in a 5:3:2 ratio (orange, yellow, slate) under the top bar and on top of the closing band. Beside the wordmark it is the same three bands stacked and clipped to a small right-pointing triangle. On the landing hero it becomes three large stacked bands with a slanted left edge, each stepped further right than the one above.

## Components

### Buttons
Plain, solid pills that say what will happen.
- **Shape:** full pill (999px), 2.75rem tall, padding 0.5rem by 1.5rem, bold 1rem text.
- **Primary:** Beak Orange fill with Back Black text and a matching orange border. One per form or decision. The label names the result, with the amount when there is one ("Send $250.00", "Approve transfer").
- **Hover / Focus:** hover deepens the orange over 160ms. Focus shows a 3px Back Black outline set 2px off the button; on black fields the outline is white. Pressing moves the button down 1px.
- **Quiet:** white fill, Back Black text, 1px Field Edge border that turns black on hover. The same size as the primary button: quiet is a colour, not a size. Used for the second choice in a pair ("Reject transfer") and for "Load the page again".
- **Small:** 2.25rem tall with 0.9375rem text, for dense places only: table rows, paging, example-question chips, the card control. Works with either colour.
- **Outline on black:** the hero's second action ("See what is inside") is a transparent pill with a 2px white border and a down arrow, the same height as the orange button beside it. It fills white on hover.
- **Round launcher:** signed in, the assistant opens from a 3.5rem round black button with a chat icon, bottom right. On the home page the launcher keeps its label ("Chat with support").
- **Full width:** the submit button at the foot of a form panel spans the panel.
- **Disabled:** 55% opacity and a "not allowed" cursor. While work is in progress the label changes to say so ("Sending…").
- **Link button:** an action that reads as an underlined text link ("Log out") in the top bar.

### Status labels
The system's chips. No background and no border.
- **Style:** a 14px line icon, then the word, in the status colour, at 0.875rem weight 600. Icons come from one set (Lucide) at stroke 2.25.
- **Vocabulary:** Held for review (pause circle, amber), Completed (check, green), Rejected (cross, red), Pending (clock, grey), Active (check, green), Frozen (snowflake, blue), Working now (check, green), Being built (dashed circle, grey).

### Tables
The main container for data.
- **Frame:** white surface, 1.5px Back Black outline, 0.875rem corners. Scrolls sideways inside the frame when it is too wide.
- **Head:** Back Black with white 0.8125rem semibold headers, left-aligned except number columns.
- **Rows:** 0.75rem by 1rem cells, text aligned to the top, 1px Row Line between rows and none after the last.
- **State:** a held row gets Held Tint across every cell; a rejected row gets Rejected Tint and a struck-through amount; the selected row is semibold.
- **Empty:** a centred line inside the same frame, with a bold sentence saying what is missing and a plain sentence saying when it will appear.
- **Loading:** grey pill-shaped skeleton bars in the shape of the rows to come, pulsing slowly.

### Panels
- **Corner Style:** 0.875rem.
- **Background:** Front White.
- **Shadow Strategy:** none (see Elevation & Depth).
- **Border:** 1.5px Back Black.
- **Internal Padding:** 1.5rem.
- **Use:** one form per panel. Numbered step lists and conversation logs use the same frame with rows divided by Row Lines.

### Inputs / Fields
- **Style:** white fill, 1px Field Edge border, 0.5rem corners, 2.75rem tall, 1rem text. The label sits above in 0.875rem semibold; a hint sits below in Quiet Ink.
- **Hover / Focus:** the border turns Back Black; focus adds the 3px black outline flush with the field.
- **Error:** a 2px Rejected Red border, and below it a red line with an alert icon and a sentence that says what is wrong.
- **Account number field:** set in the mono face.

### Amount box
The signature field, modelled on the boxed figure on a cheque.
- A 2px Back Black border, with the figure right-aligned at 1.75rem semibold.
- Directly below, on a ruled line, the same amount written out in words ("Two hundred fifty and 00/100 dollars"), so a slipped digit is easy to spot.
- Below that, a hint with the balance left after the transfer, or a red error if the amount is more than the balance.

### Messages
- **Style:** a 1.5px border in the status colour, 0.5rem corners, an icon and a sentence. Held uses Held Tint, errors use Rejected Tint, and completed stays white.
- **Use:** the result of an action, placed directly under the button that caused it.

### Navigation
- **Top bar:** a full-width Back Black bar at least 4rem tall, with the beak line beneath it. Left to right: the wordmark with its small triangular beak, the page links, then the demo notice, the person's name and role, and "Log out".
- **Links:** medium-weight Quiet White text that turns white on hover. The current page is a white pill with bold black text.
- **Demo notice:** a small outlined pill that always reads "Simulated bank with an AI assistant".
- **Mobile:** the bar's contents wrap onto more lines; nothing is hidden behind a menu.

### Conversation log
Used by both the assistant and policy questions.
- A framed white surface with one row per turn, divided by Row Lines. Each row has a narrow column naming who spoke ("You" or "Puffin") and the text beside it. There are no chat bubbles.
- Notes on a reply, such as its sources, sit below it in small Quiet Ink text.
- When empty it offers example questions as quiet buttons. While waiting it shows a skeleton bar in Puffin's row.
- Below the log: a labelled text area and one primary button.

### Beak bands (landing page only)
Three stacked links on the black hero, in orange, yellow and slate, each with a slanted left edge and black text naming one AI feature. They slide in from the right once, 90ms apart, and the text nudges right on hover or focus. Each jumps to its feature's section, which starts with a short pill marker in the same colour.

## Do's and Don'ts

### Do:
- **Do** take every colour, size and space from `frontend/styles/tokens.css`, and add a token there before using a new value.
- **Do** use Beak Orange (#f2542d) for the primary action, with Back Black text on it.
- **Do** show status as icon plus word plus colour, through the shared status label.
- **Do** write button text that says what happens, with the amount when there is one ("Send $250.00", "Approve transfer", "Load the page again").
- **Do** right-align money in tabular figures with two decimals, mark money out with a real minus sign, and money in with a plus sign.
- **Do** set account numbers, card endings and references in Source Code Pro.
- **Do** put tabular data in a table with a black head, inside one white frame with a 1.5px black outline and 0.875rem corners.
- **Do** make anything pressable a pill, and keep controls 2.75rem tall (2.25rem inside table rows).
- **Do** give every page real loading, empty and error states in plain, specific words.
- **Do** keep text contrast at WCAG 2.2 AA and show the 3px focus outline on every control (black on light, white on black).
- **Do** keep the "Simulated bank with an AI assistant" notice visible in the top bar.

### Don't:
- **Don't** use gradients, glass, blur, glow, shadows or decorative blobs.
- **Don't** nest a framed surface inside another, or wrap a whole page in a card.
- **Don't** use emoji as icons, or mix in a second icon set.
- **Don't** use Beak Yellow (#f6b93b) or Beak Slate (#8fb1c9) outside the three-band beak mark and the landing page's feature bands and markers.
- **Don't** use orange for links, headings, status or decoration inside the app; it marks the primary action.
- **Don't** put white text on orange.
- **Don't** show status by colour alone.
- **Don't** label a button "Submit", "OK" or "Confirm".
- **Don't** add motion beyond 160ms state changes and the one landing entrance, and never ignore a reduced-motion setting.
- **Don't** hard-code a colour, font size or spacing value in a component or page.
