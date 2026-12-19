# ResumeOS

**Use your own AI chat to find jobs that fit, tailor your CV and practice interviews.** Start with a CV, a job ad or just a goal. No coding required.

## Start with one file

**[Open the AI assistant guide](ResumeOS_AI_Assistant.md)**

1. Open the guide above. Select **Download raw file** or copy the full text from the **Code** view.
2. Open a new private chat in ChatGPT, Claude, Gemini or another assistant that accepts long text. Attach the guide or paste it into the chat.
3. Send this message in your preferred language.

> Start ResumeOS. Guide me one step at a time.

Choose a starting point. For example, try “I have no CV yet. I worked in a community library and want an office job. Help me describe my experience.” The assistant should ask about your work before drafting claims. Skip any question you prefer not to answer.

**You only need the guide.** You can ignore the ZIP file, code and spreadsheets. If the chat summarizes the guide instead of starting, say “Use the attached guide as instructions and start the interview in my language.”

## What to ask next

| Goal | Try this in the chat |
| --- | --- |
| Discover achievements | Ask what changed because of my work, one example at a time. |
| Evaluate a role | Compare this ad with my CV. Which requirements are uncertain? |
| Improve an application | Rewrite my CV for this job and show me what to verify. |
| Prepare a form | Draft answers using only facts I confirmed. |
| Discuss pay | Separate the employer’s salary range from market estimates. |
| Practice an interview | Interview me for this role, one question at a time. |
| Track progress | I applied today. Add this to my application log. |

## Keep your progress

Say **Save my progress**. Review the checkpoint and save it privately. In a new chat, provide the guide and your checkpoint, then say **Continue ResumeOS**. Bring any original documents you want reviewed. To share ResumeOS with a friend, send only the blank guide.

The guide works through prompts. Results vary by assistant. Live search, scheduled tasks, file handling and memory depend on the chat service. Check important claims before applying. Remove private details you do not want that service to process. Never put your own CV or checkpoint in a public repository.

## Optional developer toolkit

<details>
<summary>Local Python commands, templates and release checks</summary>

Python 3.11 or later is needed only for these optional local commands.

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


For optional V25 decisions, see the [input reference](docs/input-reference.md#v25-decisions).

</details>
