#!/usr/bin/env bash
# Two made-up admin exports. Nothing in them says which column settles the question.
set -euo pipefail
cat > feeds.csv <<'CSV'
feed_id,store_id,type,status,schedule,next_run,last_run
900038,900000411,update,start,every 4 hours,2031-05-14 16:00,2031-05-14 12:00
900039,900000412,update,pause,every 6 hours,,2031-04-30 06:00
900041,900000413,update,start,,,2031-05-14 09:12
900044,900000414,update,start,daily 01:00,2031-05-15 01:00,2031-05-14 01:00
CSV
cat > runs.csv <<'CSV'
run_id,feed_id,started_at,trigger,result,changed
88401,900044,2031-05-13 01:00,schedule,finished,12
88409,900038,2031-05-13 20:00,schedule,finished,3
88415,900038,2031-05-14 00:00,schedule,finished,0
88416,900044,2031-05-14 01:00,schedule,finished,9
88420,900038,2031-05-14 04:00,schedule,finished,5
88427,900038,2031-05-14 08:00,schedule,finished,1
88431,900041,2031-05-14 09:12,user,finished,41
88436,900038,2031-05-14 12:00,schedule,finished,2
CSV
