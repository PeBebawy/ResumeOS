# ResumeOS

ResumeOS v1.0.0 is a local toolkit for choosing roles, preparing evidence-based applications, and keeping track of outcomes. It runs with Python 3.11 or newer and the standard library. The Excel tracker is optional.

## Try it with fictional data

Extract the ZIP and open a terminal in the folder containing this README. Use `python` below, or substitute `py -3` on Windows or `python3` on macOS and Linux if your installation uses that command.

```sh
python -B -m resumeos --version
python -B -m resumeos rank --profile examples/profile.synthetic.json --evidence examples/achievements.synthetic.json --jobs examples/jobs.synthetic.json --preferences config/preferences.example.json --as-of 2030-01-15
python -B -m unittest discover -s tests -v
```

The examples describe fictional roles, organizations, and experience. Their posting links are reserved placeholders.

## Start a job search

```sh
python -B -m resumeos init
```

Open the new `private` folder. Fill in the Master Profile, Achievement Bank, and preferences, then record your first job. Follow the [onboarding guide](docs/onboarding.md) for all commands. See the [input reference](docs/input-reference.md) for field definitions, scoring, and evidence levels.

| Workflow | Command or file |
| --- | --- |
| Rank roles | `rank` for candidate fit, opportunity value, priority, and eligibility |
| Draft a CV | `cv` with one of six [Markdown templates](templates/cv) |
| Write a cover letter | `letter` using evidence that matches the role |
| Review a draft | `qa` to check for differences from the current input-based draft |
| Prepare for an interview | `interview` for questions, STAR notes, and evidence gaps |
| Record applications | [Blank Excel tracker](tracker/Application%20Tracker.xlsx) with a filterable log and status totals |
| Monitor job openings | `watch` and the [company-watch](automations/company-watch.md) and [search-watch](automations/search-watch.md) prompts |

Drafting uses deterministic templates. The CLI runs offline, with no service account or API key. Job-watch prompts are designed for a scheduler with access to the web. The local `watch` command evaluates supplied posting observations.

## Review a release

Read the [privacy and release guide](docs/privacy.md) before sharing any package. The ZIP builder takes only its reviewed file list and verifies the exact archive, including the Excel workbook. A [project instruction](docs/project-instructions.md) is available for assistants used in a private workspace.

Released under the [MIT License](LICENSE).
