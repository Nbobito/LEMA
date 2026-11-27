#import "@preview/alcyone:0.1.0"

// ── Theme ────────────────────────────────────────────────────────────────
// Change these values to re-skin the whole deck.
#show: alcyone.slides.with(
  title: "Signal & Substance",
  subtitle: "A dark, color-accented presentation template",
  author: "Your Name",
  date: datetime.today(),
  accent: rgb("#c6cfff"),
  background-color: rgb("#1a2e6d"),
  font-color: rgb("#ffffff"),
  font-size: 20pt,
  footer-label: "SIGNAL / SUBSTANCE",
  outline-page: true,
  outline-page-heading: "On the radar",
)

// ── Opening ──────────────────────────────────────────────────────────────
= The shape of what’s next

== Start with a signal

#text(fill: rgb("#7DE3D1"), weight: "bold")[IDEA 01] \
Good presentations make complex things feel clear.

Use this space for a one-sentence framing thought. Keep it direct, specific,
and easy to remember.

=== The short version

- Lead with the point
- Give the audience room to think
- Use color to guide attention

== A little structure goes a long way

#set list(marker: [#text(fill: rgb("#7DE3D1"))[◆]])

1. **Context** — What’s happening, and why now?
2. **Tension** — What is difficult, surprising, or changing?
3. **Direction** — What should happen next?

Small labels and short lines keep a slide readable from across the room.

=== Design note

Use the per-slide heading as the takeaway. Put detail in your voice, a chart,
or the next slide.

// ── A content section ───────────────────────────────────────────────────
= Make the important thing visible

== One message, three signals

Pair a short headline with a few supporting facts. Replace these examples with
your own measures, outcomes, or evidence.

#table(
  columns: 3,
  inset: 12pt,
  align: center,
  [*CLARITY*], [*MOMENTUM*], [*IMPACT*],
  [One clear idea], [A useful next step], [A result that matters],
  [Less noise], [More learning], [Visible change],
)

== A visual can do the heavy lifting

When you have a chart, photograph, or diagram, give it room to breathe.
Alcyone gives figures their own slide, with the caption underneath.

For a simple side-by-side comparison, keep each column to a few lines:

#grid(
  columns: 2,
  gutter: 24pt,
  [*TODAY*\
  Fragmented tools\
  Slow feedback],
  [*NEXT*\
  One shared view\
  Faster decisions],
)

== Make space for the memorable line

#quote(
  block: true,
  attribution: "Your source or team",
  [The best next step is the one people can see, understand, and take.],
)

// ── Close ────────────────────────────────────────────────────────────────
= Now, make it real

== Thanks

#text(size: 1.25em, weight: "bold", fill: rgb("#7DE3D1"))[One clear takeaway.] \
Your call to action, contact details, or discussion prompt goes here.
