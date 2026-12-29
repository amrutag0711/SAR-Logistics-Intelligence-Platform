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

Follow-up prompts (add the ones you actually use):

- [ ] Prompt:

## AI mistakes observed during the build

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

## My own review (fill in after testing)

| What I checked | What I found | How I fixed it |
|---|---|---|
| Ten date corrections against the Excel file | | |
| One branch total recalculated in Excel | | |
| CRM with two Supabase users | | |
| | | |

## Failure modes worth checking

- A genuine date cell being swapped by mistake.
- "Priya N" or "Rahul S" being a different person.
- A real high-margin or loss-making job flagged as a keying error.
- Reference rates differing from SAR's accounting rates.
