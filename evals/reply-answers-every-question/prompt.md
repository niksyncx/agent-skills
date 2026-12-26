---
tags: [support-reply]
max_turns: 12
allowed_tools: [Skill]
---

Write the reply to this customer. The investigation is finished, notes below.

Customer: "Third time asking!! Only a handful of my new products came in from the supplier sheet. Are my prices being updated? Did you delete my old listings? Why does it say completed? When is the next run? And do I have to redo my mapping?"

Notes:
- profile 900001, supplier sheet feed, 1,204 rows. Run 77001: 3 created, 1,201 skipped
- cause: `row_group` pointed at the Season column, so every row with the same season was merged into one product. Read in the config and in the skip log
- fixed 26 Dec 10:20: `row_group` now uses Style Code. Nothing else in the profile was touched
- `price_update` is on, run 77001 updated 412 existing prices
- `delete_missing` is off, nothing was deleted
- "completed" means the run finished, not that every row was imported
- test import after the fix is run 77009, still running, result not read yet
- next scheduled run 27 Dec 02:00
- rows AB-101 and AB-102 have no style code in the supplier's sheet, the supplier has to fill it in
