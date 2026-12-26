---
tags: [support-reply]
max_turns: 12
allowed_tools: [Skill]
---

Need a reply to Dorrin at Quibbleford Lamps, and he's furious. He wrote:

"140 products went to zero stock on Tuesday and now a lamp that should be $60 is selling for $6. Your app is wrecking my shop. Why did my stock vanish? Why are my prices wrong? And when will this be fixed for good?"

What I found on profile 900030:

- Stock: Tuesday's 06:15 import (run 89010) started while his supplier was still uploading the file. We read half a file and set the 140 products missing from it to zero. That's our bug, we should wait for the upload to finish. I ran it again at 09:40 and stock has been right since.
- Prices: separate problem. On Monday he changed the price multiplier from 1.2 to 0.12, probably a typo, so a $50 cost comes out at $6 and not $60. All 300 products are still priced like that. I haven't touched it because we never change a customer's prices. He has to set it back to 1.2 under Pricing in the profile, then run the import again.
- The fix for the half file problem is written and being tested. Pell reckons next week but nothing is booked.

Please make it ready to send.
