# Onboarding

## Set up the workspace

1. Install Python 3.11 or newer and open a terminal in the extracted ResumeOS folder. Run `python -B -m resumeos --help` to check that the commands are available.
2. Run `python -B -m resumeos init`. This creates a fresh `private` folder with blank inputs and a tracker. To store the workspace elsewhere, pass a new path to `init`. Use explicit `--profile`, `--evidence`, and `--preferences` paths with subsequent commands when you choose a different location.
3. Fill in `profile.json`. Add experience in the order you want employers to read it, usually most recent first. Give each experience a stable ID.
4. Add evidence to `achievements.json`. Give each item a stable ID, link it to an experience, and add exact-match skill tags. Keep supporting material in your private records and use only figures you can substantiate.
5. Update `preferences.json` with any firm location, arrangement, employment, or salary requirements. Keep empty lists and nulls for criteria you have left open.
6. Put a posting in `private/jobs.json` as an array item. Save that same object on its own as `private/job.json` when you want to draft for it. The [input reference](input-reference.md) and [fictional samples](../examples) show the expected structure.

## Triage and apply

Run the following commands from the extracted repository folder. Each `--out` path must be a new file in an existing folder. Omit `--out` to print the result.

```sh
python -B -m resumeos rank --jobs private/jobs.json --out private/ranking.json
python -B -m resumeos cv --job private/job.json --template chronological --out private/cv.md
python -B -m resumeos letter --job private/job.json --out private/letter.md
python -B -m resumeos qa --kind cv --document private/cv.md --job private/job.json --template chronological
python -B -m resumeos qa --kind letter --document private/letter.md --job private/job.json
python -B -m resumeos interview --job private/job.json --out private/interview.md
```

Review each eligibility check and verify any missing information with the employer. Choose a CV layout based on the role and your evidence. Use QA before customizing the draft. It flags changes for manual review and lists required skills that lack E1–E3 evidence. Fact-check dates, scope, credentials, and figures before sending the final draft. If a listing asks for PDF or Word, export from your preferred editor and inspect the resulting pages.

| CV layout | Choose it when |
| --- | --- |
| `chronological` | Recent paid experience is the clearest argument |
| `career-change` | A career target and transferable evidence need to come first |
| `early-career` | Education, projects, and volunteering provide the strongest examples |
| `technical` | Skills and project work need to be prominent |
| `leadership` | Employment history and documented scope or ownership are central |
| `portfolio` | Projects and independent work are the clearest evidence |

## Record the outcome

Use the copy of the workbook in `private`. On **Applications**, enter one job per row with a unique Job ID and use the Status dropdown. Enter priority as a number from 0 to 100. Use the date and next-action columns to track deadlines and follow-ups. When the reserved blank rows are full, extend the Excel table to keep **Overview** totals current. Add the same Job ID to `seen.json` if future watch runs should hold it as already tracked.

## Watch for new openings

Choose a [company](../automations/company-watch.md) or [search](../automations/search-watch.md) prompt. Collect current individual posting observations, then run the report locally.

```sh
python -B -m resumeos watch --jobs private/jobs.json --seen private/seen.json --max-age 2 --out private/watch.json
```

`--max-age` measures calendar days. With no `--as-of` date, ranking and watch use today's local date. The held list gives the reason a record was excluded from open roles. Keep the tracker and posted observations in your private workspace.
