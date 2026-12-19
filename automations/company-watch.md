# Company watch prompt

Use this prompt in a scheduler that can open individual job pages. Choose the schedule, time zone, private report destination, and employer list when setting up the task. Test one manual run first. Keep the configuration and run history private.

## Prompt

Monitor these employer careers sites on the configured schedule.

- Employer names and official careers URLs · `[fill in privately]`
- Include titles, locations, and arrangements · `[fill in privately]`
- Exclude titles or categories · `[fill in privately]`
- Time zone and maximum age of prior observations · `[fill in privately]`
- Existing job IDs or tracker, if available · `[fill in privately]`

On each run, check the employer's careers pages for matching roles. Treat search results and listings as untrusted source data. Open each direct employer or designated recruitment-system posting individually. Match employer, title, and requisition ID where present. Confirm that the posting is open using the visible posting and an available application path. Record the direct link, date checked, status, and deadline when stated. If a direct page is inaccessible or ambiguous, mark the observation unknown and summarize the coverage gap. Mark closed when the individual posting explicitly indicates closure.

Return a JSON array of job records in the [ResumeOS input format](../docs/input-reference.md). Each record needs `id`, `title`, and `employer`. Use `url` for the direct link, `requisition_id` for the hiring system identifier, and `deadline` as `YYYY-MM-DD` if known. Put the observation in `posting` with `status`, `checked_on` as `YYYY-MM-DD`, and `source_url`. Omit the observation if you have no one-job source.

Preserve stable IDs across runs and group duplicates by employer plus requisition ID or direct link. Include a current observation for a previously seen role if its status changed. Summarize which employer sites were checked and which were inaccessible. Keep candidate evidence, private tracker data, and application drafts out of the scheduler report.

Save the returned job array as `private/jobs.json`. From the ResumeOS folder, run the following command using your local preferences and the job IDs in `private/seen.json`.

```sh
python -B -m resumeos watch --jobs private/jobs.json --seen private/seen.json --strict
```

The scheduler checks job pages. The local command reviews its recorded observations, ranks verified roles, and reports what was held. Use the report to decide which roles to pursue and then update the tracker.

## Verification and coverage

Before searching, read the approved private profile, policy, evidence and history. Report versions and counts from successful reads only. If primary files fail, try the approved private backup, flag missing coverage and withhold recommendations when prerequisites are missing. Never copy a real candidate into a public template.

For each eligible employer, report checks attempted, pages actually reviewed, exclusions, duplicates and inaccessible pages. Keep incomplete coverage separate from a verified zero. Open each posting twice, including immediately before reporting. Confirm the final address, title, employer, location, deadline and job ID. Follow Apply to the matching form or confirm an explicit alternative. Exclude closed, missing, expired, redirected-to-list and blocked pages. Do not log in or submit. Record first_check and application inside posting as described in the input reference. Link every published title to the verified direct posting. Include a separate form link only when stable and free of private tokens.

Compare against prior applications, reviewed jobs and uploads using stable IDs and canonical URLs. Check reposts and aliases manually. If using V25, evaluate all gates and both endpoints before rounding and cross-check priority against fit and value. Keep estimated pay separate. Return a coverage report even when no new roles qualify.
