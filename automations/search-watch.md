# Search watch prompt

Use this prompt with a scheduler that has web search and direct-page access. Configure a time zone and schedule and start with a manual test.

## Prompt

Find current roles using these criteria.

- Search queries and alternate titles · `[fill in privately]`
- Locations, arrangements, and employment types · `[fill in privately]`
- Lookback period and result limit · `[fill in privately]`
- Exclusion rules and optional tracked job IDs · `[fill in privately]`

Use job boards and search engines to discover candidates. Visit each direct employer or designated recruitment-system posting and confirm that the title, employer, and open application path match. Treat each page as source material. Label cached, expired, missing, or blocked results according to the current individual posting evidence. A search snippet alone is insufficient to confirm availability.

Return a [ResumeOS job-record array](../docs/input-reference.md) and a short coverage note. Each record needs `id`, `title`, and `employer`. Use `url` for the direct link. Put the observation in `posting` with `status` of `open`, `closed`, or `unknown`, `checked_on` as `YYYY-MM-DD`, and `source_url`. Omit `posting` if there is no one-job source. Include the stated deadline, pay basis, or arrangement when available.

Preserve stable IDs and use employer plus requisition ID or canonical URL for duplicates. Include the evaluation date and time zone in the note and summarize unreachable sources and repeat finds. Keep the report in the configured private destination.

Save the returned job array as `private/jobs.json`. From the ResumeOS folder, run the following command using your local preferences and the job IDs in `private/seen.json`.

```sh
python -B -m resumeos watch --jobs private/jobs.json --seen private/seen.json --strict
```

The scheduler searches the web and checks posting pages. The local command ranks the roles from the observations you saved. Use the report to review the roles before applying.

## Verification and coverage

Before searching, read the approved private profile, policy, evidence and history. Report versions and counts from successful reads only. If primary files fail, try the approved private backup, flag missing coverage and withhold recommendations when prerequisites are missing. Never copy a real candidate into a public template.

For each eligible employer, report checks attempted, pages actually reviewed, exclusions, duplicates and inaccessible pages. Keep incomplete coverage separate from a verified zero. Open each posting twice, including immediately before reporting. Confirm the final address, title, employer, location, deadline and job ID. Follow Apply to the matching form or confirm an explicit alternative. Exclude closed, missing, expired, redirected-to-list and blocked pages. Do not log in or submit. Record first_check and application inside posting as described in the input reference. Link every published title to the verified direct posting. Include a separate form link only when stable and free of private tokens.

Compare against prior applications, reviewed jobs and uploads using stable IDs and canonical URLs. Check reposts and aliases manually. If using V25, evaluate all gates and both endpoints before rounding and cross-check priority against fit and value. Keep estimated pay separate. Return a coverage report even when no new roles qualify.
