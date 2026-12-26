---
tags: [internal-note]
max_turns: 12
allowed_tools: [Skill]
---

Can you turn this into an update for the team channel? Support and dev will both read it cold, and support will use it to answer the shop.

My notes, 10 March:
- profile 900020, supplier is Tarnwick Wholesale
- since 9 March every import brings in 1,700 products. It used to be 2,000, last full one was run 88030 on 8 March
- the 300 that are missing are still in the shop, but their stock numbers are frozen at 8 March, so they could oversell
- first suspect was our release on the morning of 9 March, it touched the code that reads files. Put the 9 March file through the version from before the release (run 88040) and got the same 1,700. So it's not the release, no rollback needed
- second suspect: Tarnwick's export has started leaving out products with no barcode. Looked at 10 of the 300 and none of them has one. Pretty sure that's it tbh. Haven't looked at the other 290 and can't see their export from here
- asked Orla at Tarnwick if they changed anything on 9 March. She's checking with whoever runs their export and will answer by 12 March
- I'm keeping hold of this one until then
