# Accessibility review

## Scope and boundary

This is a practical prototype review, not a Section 508 certification or a
substitute for formal assistive-technology testing. The public flow was checked
on July 31, 2026, and the final-candidate local browser audit was repeated on
August 12 and August 13, 2026, using macOS 15.7.4 and the Codex in-app browser.
The deployed CSS contract was then rechecked after an August 13 application-only
redeploy from the clean final-candidate branch, and the live reviewer path was
rechecked again on Friday, August 14, 2026.

## Completed checks

| Area | Evidence | Result |
| --- | --- | --- |
| Page structure | English document language, descriptive title, one main landmark, header and footer landmarks, and a labelled complementary region. | Pass |
| Heading order | One level-one heading, followed by level-two sections and level-three evidence-card headings with no skipped level. | Pass |
| Control names | Every input, select, file input, and button exposes a label or accessible name; required controls retain native required semantics. | Pass |
| Keyboard order | No positive `tabindex` values. A prior native Chrome check confirmed that Tab exposes the skip link and Enter moves focus to `main-content`. | Pass for the tested path |
| Result focus | The Match, Mismatch, and Human review example responses each move focus to their correctly labelled result section and expose a visible three-pixel focus outline. | Pass |
| Errors and progress | Handled errors use a focused `role="alert"` with labelled guidance for the next action; progress uses `role="status"` with polite live-region behavior; native required-file validation focuses the file control. | Pass for implemented and previously exercised paths |
| Non-color status | Every decision includes visible status text and a symbol in addition to the colored border or background. | Pass |
| Reflow | At 640 CSS pixels and 320 CSS pixels, the page had no horizontal document overflow. The 320-pixel view used single-column fields and result comparisons; the three example buttons stacked at full available width. | Pass |
| Target size | The August 12 audit found the three compact example buttons at only 46 CSS pixels high. The final-candidate stylesheet now sets both the shared button contract and compact example buttons to a 48-pixel minimum; the local browser recheck and executable stylesheet test pass. On August 13, the public review URL was found to still serve the older 44/46-pixel CSS, so commit `1896116` was redeployed application-only and the live stylesheet now exposes both 48-pixel minimums. The file input still sits inside a labelled upload target measured above 148 pixels in the 320-pixel view. | Pass after correction and redeploy |
| Reduced motion | Smooth scrolling is disabled and the nonessential spinner animation now stops when `prefers-reduced-motion: reduce` is active. | Pass after correction |
| Browser console | No warnings or errors after the corrected deployment loaded. | Pass |

The August 5 reviewer rehearsal rechecked the deployed Match, Mismatch, and Human
review paths. Each exposed the expected result title and scenario explanation,
focus landed on that result, all nine evidence cards remained available, and the
320-pixel example controls reflowed without overflow. No browser-console warning
or error was recorded.

The August 12 local final-candidate audit rechecked the first-time reviewer
path after a publication-oriented clean-clone install. It reproduced one
concrete accessibility defect: the Match, Mismatch, and Human review example
buttons rendered at 46 CSS pixels high rather than the intended 48-pixel
minimum. The correction raised the shared button minimum to 48 pixels and added
an executable stylesheet guard. The 320-pixel local recheck then confirmed all
three example buttons at 48 pixels high with no horizontal overflow.

Later that day, a separate independent browser audit against the deployed URL
rechecked the no-setup reviewer path. The home page still exposed the no-upload
examples and core producer/address guidance, the Match example still rendered
the expected explanation and result state, the browser console remained free of
warning and error entries, and a 320-by-844 viewport still measured 320 CSS
pixels wide with a 288-pixel main content column and no horizontal document
overflow.

On August 13, a fresh clean-clone browser rehearsal repeated the concrete
reviewer interactions from an outsider's starting point. Match, Mismatch, and
Human review examples again moved focus into the result region with the expected
scenario explanation. A submit attempt with every other required field completed
and no upload selected focused the file input and exposed the browser's native
`Please select a file.` message. The 320-by-844 viewport still showed no
horizontal overflow, and all three compact example buttons remained at the
intended 48 CSS pixels high with no browser-console warning or error entries.

During the August 13 three-hour finalization check, the same clean clone was
retested in the Codex in-app browser without any source change. The Match,
Mismatch, and Human review examples again moved focus to the result container
itself: a `SECTION` with `aria-labelledby="results-title"`, `tabindex="-1"`,
and `data-results`. A second missing-file submission still focused the
`label_file` control with the browser's native `Please select a file.` message.
At 320 by 844 CSS pixels, the document still had no horizontal overflow and all
three compact example buttons still measured exactly 48 CSS pixels high. No
browser-console warning or error entries were recorded.

Later that day, a deployment-alignment check compared the clean branch with the
public review URL and found that the live site was still serving the older
stylesheet values of 44 CSS pixels for `.button-compact` and 46 CSS pixels for
the shared `.button` contract. The clean branch head `1896116` was then
redeployed application-only to `ttb-review`. A direct fetch of
`/static/styles.css` now shows both button rules at 48 CSS pixels, aligning the
public review URL with the reviewed accessibility correction.

On Friday, August 14, 2026, a fresh live reviewer audit rechecked the deployed
no-setup path after the final-candidate source remained unchanged. At 320 by
844 CSS pixels, the home page again kept a 288-pixel main content column with
no horizontal overflow, and all three example buttons still measured exactly 48
CSS pixels high. Match, Mismatch, and Human review examples again moved focus
to the result `SECTION` itself with `aria-labelledby="results-title"` and
`data-results`, a submit attempt with the other required fields completed and
no upload selected again focused the `label_file` control with the browser's
native `Please select a file.` message, and the browser console again remained
free of warning and error entries.

## Native screen-reader boundary

Native VoiceOver speech, reading-order, form-control, live-region, and result
announcement testing was not run during this prototype review. The completed
semantic, keyboard, focus, non-color, reduced-motion, target-size, and reflow
checks are useful accessibility evidence, but they are not a substitute for an
assistive-technology audit. Do not describe this review as VoiceOver-complete or
as Section 508 certification.

## Follow-up criteria

In a future formal accessibility review, exercise the home page, form labels
and hints, synthetic-sample result, status cards, progress announcement, and one
handled error. Record the browser combination, any unexpected announcement or
focus movement, and the exact correction or boundary.
