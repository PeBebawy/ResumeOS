# Input reference

All inputs are UTF-8 JSON. Use one-line text values, a JSON array where a list is called for, and `null` or omission for an unknown optional job field. Field names are case-sensitive. Skill and allowed-value comparisons ignore outer whitespace and case. Use the same tags on both sides for abbreviations and synonyms you have verified.

## Master Profile

| Field | Format |
| --- | --- |
| `name` | Text. Required to draft a CV or letter |
| `contact`, `education` | Arrays of display text |
| `headline`, `summary`, `target` | Optional short text |
| `experience` | Ordered array. Each object has unique `id`, `title`, optional `organization` and `period`, and `context` |
| `experience[].context` | `employment`, `project`, `education`, `volunteer`, or `independent` |

The CV preserves the order of experiences within each section. Keep personal contact fields to the details you intend to give a recruiter.

## Achievement Bank

Use an array of objects. Each has a unique `id`, an `experience_id` that exists in the profile, a one-line `statement`, `level`, and an optional `skills` array. Add optional `situation`, `task`, `action`, and `result` text for the interview notes. Record your contribution and actual outcome, with a figure only when supported.

| Level | Meaning | Fit score for a matching skill |
| --- | --- | ---: |
| E1 | Direct, documented achievement with clear ownership and result | 100 |
| E2 | Direct, substantiated use with an example | 85 |
| E3 | Substantiated transferable or contextual use | 60 |
| E4 | Partial or preliminary evidence that needs confirmation | 30 |
| E5 | No usable evidence for the claim | 0 |

CV, letter, and interview examples use E1–E3. Evidence attached to projects, education, volunteering, or independent work retains that context. Open each figure or credential against your own records before submitting.

## Job records

Use a single object for `--job` and an array for `--jobs`. See the [example job](../examples/job.synthetic.json).

| Field | Format |
| --- | --- |
| `id`, `title`, `employer` | Required text. Job IDs must be unique in a batch |
| `location`, `arrangement`, `employment` | Text or unknown. Use consistent labels such as `onsite`, `hybrid`, or `remote` |
| `required_skills`, `preferred_skills` | Arrays of exact-match skill tags. Use an empty array when none have been classified |
| `salary` | Optional listed range with numeric `min` and `max`, three-letter uppercase `currency`, and `period` of `hour`, `month`, or `year` |
| `opportunity` | Optional object with ratings from 0 to 100 for `scope`, `growth`, and `interest`. Leave a rating out when you lack a basis |
| `url`, `requisition_id` | Direct HTTPS posting link and optional employer requisition ID |
| `deadline` | Optional calendar date, `YYYY-MM-DD` |
| `posting` | Optional object with `status` of `open`, `closed`, or `unknown`, `checked_on` date, and `source_url`. For watch, the source must match the individual `url` |

## Preferences and scoring

| Preference | How it is used |
| --- | --- |
| `allowed_employment`, `allowed_arrangements`, `allowed_locations` | Firm allowed values. An empty array imposes no constraint |
| `minimum_salary` | Optional hard floor with `amount`, `currency`, and `period` |
| `target_salary` | Optional aim on the same currency and period as the minimum, when both are set |
| `required_weight` | Required share of candidate fit when both groups are scored. Default 0.8 |
| `fit_weight` | Candidate-fit share of priority when both fit and opportunity are scored. Default 0.65 |
| `opportunity_weights` | Nonnegative weights for `scope`, `growth`, `interest`, and `compensation`. Each defaults to 1. Set a weight to zero to omit a factor |

**Candidate fit** uses the highest evidence score for each listed skill. It averages required and preferred groups separately, then combines them. A listed skill with no evidence scores zero.

**Opportunity value** is a weighted average of known ratings and comparable compensation. Compensation scores the listed midpoint as a percentage of the target, capped at 100. A target of zero scores 100 when a comparable range exists. The engine compares currency and period exactly and performs no conversion.

**Application priority** blends fit and opportunity. For each weighted average, the available positive-weight inputs are rescaled. An average with none of those inputs returns `null`. A high score based on few known factors needs context, so the output includes per-skill evidence IDs and underlying opportunity inputs.

**Eligibility** is `FAIL` for explicit conflicts, a supplied closed observation on or before the evaluation date, or a deadline already passed. It is `CONDITIONAL` for unknown firm criteria, a listed salary range crossing the minimum, or required skills below E3 evidence. All other cases are `PASS`. Results sort by eligibility, then descending priority, then Job ID. A `PASS` classification reflects the defined checks. Verify work authorization, posting accuracy, and other application terms separately.

**Watch freshness** requires a direct source observation marked open on or within the configured number of calendar days before the evaluation date. A deadline still applies on its listed day. The report holds stale, future-dated, mismatched, closed, and unknown observations. It groups by canonical URL or employer plus requisition ID and keeps the newest observation. Same-day observations with conflicting verification outcomes are held. If a group contains a Job ID in `seen.json`, it is held as already tracked. An open posting can still be a poor fit and carry `FAIL` eligibility.

## V25 decisions

Run `python -B -m resumeos decide examples/assessment.synthetic.json`. Copy the example outside version control to use real assessments. The existing skill-based rank command and this optional manual assessment use different inputs. Never assume a score from one is a score from the other.

Supply A (skills and tasks), B (competitive evidence), C (career value) and optional conditions as points from 0 to 100 or ordered pairs. Use documented experience once per dimension. For a consistent rubric, weight A by requirements, tasks, seniority, tools, domain, results and differentiators (30/20/15/10/10/10/5). Weight B by level, autonomy, results and distinctive experience (30/30/25/15). Weight C by field, progression, learning and international exposure (35/30/20/15). Keep CV quality separate. The CLI accepts these assessed totals directly.

Use PASS, CONDITIONAL or FAIL for every gate. A confirmed obstacle wins. Use one gross base pay currency and period throughout. Policy fit and salary pairs specify reserve and main thresholds. Pay accepts a confirmed range or a single confirmed offer that overrides it. Estimates, bonus and equity cannot qualify a role. Missing salary gives a salary score of 0 to 100. Below reserve, salary scores zero. Otherwise S = max(0, 100 − scale / (pay − offset)). Set offset below reserve and scale above zero. Values in the example are fictional.

D = 70% salary score + 30% conditions. Fit = (35A + 25B)/60. Value = (15C + 25D)/40. Priority = 60% fit + 40% value. Decisions use unrounded endpoints. A failed gate or an upper endpoint below reserve means DECLINE. Unknown gates, unknown pay or a threshold crossing mean CHECK. Otherwise both main thresholds give MAIN and other eligible cases give RESERVE. Scores remain diagnostic for declined roles.

## Strict watch

Add `--strict` to watch. Record the first opening date as posting.first_check and the second as posting.checked_on. The scheduler must actually revisit the posting. Set posting.application to an object such as `{"kind":"form","matching":true,"url":"https://careers.example.invalid/apply/1"}`. Use alternative for an explicit alternate route, blocked for inaccessible forms. The local program checks the supplied observations only. It cannot prove a visit occurred. Supply `--history private/history.json` with an array of objects containing id, url or employer plus requisition_id. Preserve meaningful query IDs. Only save stable public links.
