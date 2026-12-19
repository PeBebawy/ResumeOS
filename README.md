# ResumeOS

ResumeOS helps you record your experience once and reuse it across job applications. Use the templates with your own AI assistant, or run the local toolkit with Python 3.11 or newer.

## New in 1.1

Try a decision with fictional evidence scores and pay thresholds.

```sh
python -B -m resumeos decide examples/assessment.synthetic.json
```

See the [decision and verification guide](docs/input-reference.md#v25-decisions) for salary ranges, qualification gates, history matching and the optional strict watch mode. Keep your own policy in the private workspace.

## What you get with ResumeOS

- **Decide which jobs are worth your time.** Rank roles against your skills and preferences. See what fits and which requirements you still need to check.
- **Tailor a CV to each job.** Choose from six templates and use the copy-paste prompt with your own AI assistant. This workflow requires no Python.
- **Prepare cover letters and interview answers from the same evidence.** Reuse documented examples of what you did and the results you achieved.
- **Stay on top of applications.** Record deadlines, statuses, and follow-ups in the blank Excel tracker.

## Tailor a CV with AI without Python

1. **Prepare your information once.** Write down your roles, dates, education, and skills. Add examples of what you did and the results you can support. Plain-text notes work, or you can use the blank [Master Profile](templates/master-profile.json) and [Achievement Bank](templates/achievement-bank.json).
2. **Add the job ad and choose a layout.** In your AI assistant, provide the ad text, your profile, your achievements, and one of the six [CV templates](templates/cv). Attach the files or paste their contents.
3. **Copy the prompt below.** Review the draft against your records before sending it. For each new application, reuse your profile and achievements with the new job ad.

```text
Tailor my CV to this job ad using the supplied ResumeOS template, profile, and achievement bank. Put the most relevant experience first and use the employer's terminology where it accurately describes my work. Follow the template's section order and write the CV in Markdown.

Use only facts supported by my profile and achievement bank. Keep employment, projects, and volunteering clearly labeled. Flag requirements I lack evidence for. Give me the CV draft first, then a short list of claims or details to verify before I send it.
```

Keep personal files in your own workspace. Share only the information the AI assistant needs for the draft, and add your contact details to your local copy if you prefer. See the [private career assistant instructions](docs/project-instructions.md) for using AI across the wider application workflow.

## How it works

The local Python toolkit follows these steps.

1. **Enter your information.** The Master Profile holds your experience and education. The Achievement Bank holds specific examples of what you did and the skills you used. Your preferences describe the jobs you want.
2. **Add a job ad.** Save the role, requirements, and other details in a structured text file (JSON). ResumeOS compares those details with your preferences and evidence, then explains the score.
3. **Draft and review.** Generate a CV or cover letter using your recorded facts, review it, and track the application in Excel if you like.

The commands run locally without internet access or an API key. Find job ads yourself or use a separate scheduler with web access. The local `watch` command reviews the posting status and dates you supply and groups duplicate listings.

## Try it with fictional data

On GitHub, use **Code → Download ZIP**, then extract the download. Open PowerShell or another terminal in the folder containing this README. Use `python` below, or substitute `py -3` on Windows or `python3` on macOS and Linux if that is how you usually start Python.

```sh
python -B -m resumeos --version
```

Follow the [worked example](docs/onboarding.md#worked-example-from-job-ad-to-cv) to see a fictional job ad become a scored role and a CV draft. The example uses the files included in the download and takes no personal information.

## Start a job search

```sh
python -B -m resumeos init
```

Open the new `private` folder. Fill in the Master Profile, Achievement Bank, and preferences, then record your first job. Keep your inputs and drafts in that folder, which Git is configured to ignore. Follow the [setup guide](docs/onboarding.md#set-up-your-own-workspace) for the commands and the [input reference](docs/input-reference.md) for field definitions and scoring.

| Workflow | Command or file |
| --- | --- |
| Rank roles | `rank` for candidate fit, opportunity value, priority, and eligibility |
| Draft a CV | `cv` with one of six [Markdown templates](templates/cv) |
| Write a cover letter | `letter` using evidence that matches the role |
| Review a draft | `qa` to check whether the draft matches the current source files |
| Prepare for an interview | `interview` for questions, STAR notes, and evidence gaps |
| Record applications | [Blank Excel tracker](tracker/Application%20Tracker.xlsx) with a filterable log and status totals |
| Monitor job openings | `watch` and the [company-watch](automations/company-watch.md) and [search-watch](automations/search-watch.md) prompts |

## Review a release

Run the bundled tests with `python -B -m unittest discover -s tests -v`.

Read the [privacy and release guide](docs/privacy.md) before sharing any package. The ZIP builder takes only its reviewed file list and verifies the exact archive, including the Excel workbook. A [project instruction](docs/project-instructions.md) is available for assistants used in a private workspace.

Released under the [MIT License](LICENSE).
