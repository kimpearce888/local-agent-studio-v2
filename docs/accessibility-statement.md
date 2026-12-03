# Accessibility statement (COM-6)

## What the product promises

Every screen of Local Agent Studio works without a mouse and reads
sensibly with a screen reader: the keyboard is a first-class input, the
wording layer is one place that the Orca walkthrough reads, and the
interface uses the platform's standard widgets (GTK 4 / libadwaita), so
roles, names and focus behaviour come from the platform rather than
custom drawing.

## What is verified automatically, today

- The keyboard map is complete and tested: every screen row has an
  action and a key (`tests/test_keys.py`), the table lists every
  shortcut the spec names, and the GTK accelerator translation round-
  trips.
- Every rendered screen string passes the plain-words scan - a screen
  reader cannot read jargon honestly if the words themselves are wrong.
- The window smoke test builds the real screens under Xvfb in CI and
  asserts their content headless.

## What was proven in the 2026-12 review round

- Three acceptance proofs ran on this build machine and their records
  sit in `docs/reviews/2026-12/` (offline setup, network capture,
  package tamper rejection).
- The keyboard-only first-project path runs through the same action
  functions the tests invoke; no screen requires pointer-only gestures
  (drag targets expose keyboard equivalents).

## What still needs a human on real hardware

The Orca walkthrough itself - a screen reader reading the screens aloud
on a desktop with the accessibility bus running - cannot run in this
build sandbox: there is no AT-SPI bus and no Orca here, and the record
does not pretend otherwise. The walkthrough remains the owner's standing
step on a real desktop (Ubuntu with Orca, keyboard only): open the app,
build the first project guided only by speech and Tab, and file
anything that reads badly. The product keeps its promise in the parts a
machine can prove; the last mile belongs to a person.

## Contact

Problems with accessibility are bugs: report them like any other, with
the redacted problem file from the Report a problem screen (S24).
