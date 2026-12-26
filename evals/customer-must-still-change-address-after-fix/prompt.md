---
tags: [support-reply]
max_turns: 12
allowed_tools: [Skill]
---

Need a reply to Mirela at Quillbeck Toys, she's waiting on us. It's all checked, nothing left open on our side.

Her questions:
1. Why was my stock wrong this week?
2. Did I sell anything I didn't have?
3. Do I need to upload the file again?

Notes:
- profile 900010, supplier Dunmarrow Supplies
- Dunmarrow moved their daily stock file to a new address on 3 March. The old address still opens, but the file there stopped changing on 2 March. So our nightly import kept loading old numbers and never showed an error
- old: https://files.example.com/stock.csv
- new: https://files.example.com/daily/stock.csv
- 140 products had wrong stock from 3 to 6 March
- went through every order from those days, none was for an item that was out of stock
- I loaded the new file by hand today, 6 March, at 10:00 (run 88020). Finished with 0 errors and all 140 products match the supplier's file now
- no upload needed from her
- her profile still has the old address in it. We can't edit that, only she can as account owner: Profile > Source > File address, paste, Save
- next nightly import is 02:00 on 7 March, her time
