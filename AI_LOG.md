# AI usage log

**Assistant:** Claude (Anthropic). It profiled the dataset, wrote the code, tests and documentation,
and ran them. I am responsible for reviewing and being able to explain the work.

## Key prompts

The build was started from one detailed prompt that I wrote. Four instructions in it mattered most
(quoted):

1. "You MUST inspect the actual dataset and derive all results from it. Never invent data, financial
   numbers, exchange rates or data-quality findings."
2. "Never silently delete suspicious records. Preserve an immutable raw dataset... Maintain a
   record-level audit trail."
3. "Never add INR, USD and AED amounts directly... If verified exchange rates are unavailable, do not
   present mixed-currency totals as reliable INR figures."
4. "Do not mark tests as passed unless they actually run successfully."

Follow-up prompt that changed the interface (quoted as typed):

5. "i want professional not like child made this it have well proper everything"

## AI mistakes observed during the build

Mistakes 1 to 5 were found by the AI while running and checking its own code. Items I noticed are under
"Gaps I noticed".

1. **Wrong first date rule.** The profiling script assumed every Excel date cell had day and month
   swapped. It crashed with `month must be in 1..12` because some cells have days above 12.
   *Fix:* swap only when the result falls in the period proven by text dates, then check against the
   booking-to-invoice sequence.
2. **Column name collision.** A column called `flags` clashed with the built-in pandas
   `DataFrame.flags`, raising `AttributeError`. *Detected* by running the report on the real file.
   *Fix:* renamed to `issue_flags`.
3. **Unconverted data in the before/after comparison.** Cleaned rows were passed in without INR
   columns (`AttributeError: fx_rate`). *Detected* by running it. *Fix:* convert inside the function.
4. **Test checking the wrong element.** A filter test compared the CSS block instead of the KPI cards
   and failed. *Fix:* select the element containing `class="kpi-row"`.
5. **Wrong booking period.** The date rule counted invoice and payment months as booking months, so
   cancelled job SAR26140 was read as 9 Dec instead of 12 Sep. *Detected* when a new date-range caption
   showed December. *Fix:* use booking dates only. Financial totals did not change; swapped dates went
   from 955 to 953 and ambiguous dates from 22 to 14.

## Gaps I noticed

- **Setup instructions for SQL.** They did not say clearly that the SQL files run in Supabase. I noticed
  when I tried them in PowerShell and MySQL Workbench.
- **Private repository.** They did not mention that Streamlit needs extra permission to see it. I noticed
  when Streamlit said the repository did not exist.
- **Interface.** The first designs looked basic. I noticed on the live site and asked for changes.

## My own review

| What I checked | What I found | How I fixed it |
|---|---|---|
| CRM with two Supabase users | User 1 added and edited an enquiry; user 2 saw no enquiries | No fix needed |
| Tests on my Windows laptop | 47 passed (earlier version) | No fix needed |
| Ten date corrections against the Excel file | Not yet checked | |
| One branch total recalculated in Excel | Not yet checked | |

## Failure modes worth checking

- A genuine date cell being swapped by mistake.
- "Priya N" or "Rahul S" being a different person.
- A real high-margin or loss-making job flagged as a keying error.
- Reference rates differing from SAR's accounting rates.
