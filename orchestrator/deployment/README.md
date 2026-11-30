This is only for registering the weekly cron, and could very easely be bundeled with one of the other pipelines, 
but for seperation of concerns it is put here in it's own image.
But proberbly on the list of unpractical things to do in the name of following good principles.

`weekly-pipeline` now runs `ingest-flow/ingest`, then `labeling-flow/labeling`, then `features-flow/features`, one after another. Each step raises if it does not finish, so a failed step stops the rest. Rebuild this image (`docker compose build deployWeeklyFlow`) after editing `flow.py`, because the code is copied in.
