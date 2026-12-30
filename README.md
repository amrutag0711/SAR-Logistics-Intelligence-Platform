# SAR Logistics Intelligence

Sales and operations dashboard, data-quality report and enquiry tracker built for the SAR Group
**Strategy & Data Engineer Intern** take-home assignment.

The first version was built with Claude and committed in one go. Later changes are committed individually.

- Live URL: https://sar-logistics-intelligence-platform-didyyvbqx7d4vtchmoikvk.streamlit.app
- Repository: https://github.com/amrutag0711/SAR-Logistics-Intelligence-Platform

## Key findings

Bookings from September to November 2026. Unpaid ageing is measured as of 15 December 2026.

| Measure | Result |
|---|---:|
| Revenue | ₹36.45 Cr |
| Gross profit | ₹5.18 Cr |
| Gross profit margin | 14.22% |
| Jobs (cancelled excluded) | 1,385 |

| Needs attention | Jobs | Value |
|---|---:|---:|
| Unpaid for over 60 days | 175 | ₹4.78 Cr revenue |
| Negative gross margin | 20 | ₹1.11 Cr loss |
| Delivered but not invoiced | 18 | ₹41.10 lakh revenue |

**Read with care**

- Nine jobs look like keying errors. They are included above and change who leads on gross profit.
- USD and AED amounts use reference exchange rates that SAR has not approved.

## 1. Assignment coverage

| Part | Delivered |
|---|---|
| A. Dashboard | Five KPIs; Month, Zone, Branch, Salesperson, Mode, Direction filters; zone and branch comparison; salesperson ranking by revenue and GP; negative margins, unpaid > 60 days, delivered not invoiced |
| B. Data quality | Every issue with examples, counts, action and reason; before/after totals and bridge; branch correction list; CSV export |
| C. CRM | Add, edit, delete; stages New/Quoted/Won/Lost; due-today and overdue lists; persistent storage; Supabase Auth and Row Level Security |

**Extras:** calculated insights, date/status/customer/revenue filters and reset, CSV and Excel exports,
data transparency panel, pipeline statistics, CRM search, configurable exchange rates, optional app password,
light and dark themes.

## 2. Stack and architecture

Python 3.11+, Streamlit, pandas, NumPy, Plotly, OpenPyXL, Supabase PostgreSQL, SQLite (development only), pytest.

```
Excel ─ data_loader ─ data_cleaning ─► cleaned rows + audit trail
                                        │
                          currency (INR) ─► analytics / exceptions ─► Streamlit pages
CRM page ─ validation ─ database ─► Supabase (RLS)  or  SQLite
```

Calculation code has no Streamlit dependency, so it is tested directly.

```
app.py                  entry point, routing, dataset and rate loading
config.py               business rules and reference rates
src/                    loader, cleaning, currency, analytics, exceptions, highlights, validation, database, reporting
src/components/         sidebar, sign-in, shared styling, filters, KPI cards, charts, tables
src/pages/              one module per page
supabase/               schema.sql, rls_policies.sql
tests/                  pytest suite and rls_check.sql
scripts/                generate_report.py
data/                   dataset goes here (git-ignored)
docs/                   generated data-quality report
```

## 3. Run locally

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
# copy the Excel file into data/
streamlit run app.py
```

The dataset is found in this order: `SAR_DATA_PATH`, `data/*.xlsx`, then the sidebar uploader.

## 4. Data cleaning

The source file is never modified. Each change, flag or exclusion is one row in the audit trail
(source Excel row, job, field, original, corrected, action, reason).

| Finding (1,530 raw rows) | Rows | Treatment |
|---|---|---|
| Dates stored as DD/MM/YYYY text | 1,313 | Parsed day-first |
| Excel date cells with day and month swapped | 953 | Swapped back |
| USD / AED amounts (after removing duplicates) | 120 | Converted |
| Salesperson spelling variants | 34 | Standardised to the only matching name in the branch |
| Exact duplicate rows | 30 | Excluded |
| Ambiguous booking date, no invoice to confirm | 14 | Swap rule applied, flagged |
| Negative gross profit | 20 | Kept and flagged |
| Delivered without invoice | 18 | Flagged |
| Cancelled with revenue or cost | 10 | Left out of financials |
| Suspected 10× keying errors | 9 | Kept, flagged, shown as a sensitivity |
| Invoice before booking | 8 | Flagged |
| Pune rows marked North | 6 | Corrected to West, flagged |
| Booking date resolved by sequence | 3 | Flagged |

A row can have more than one issue. No conflicting duplicate job numbers, missing required values,
invalid status/mode/direction, negative amounts or payment-before-invoice cases were found.
The file has no "Paid" status, so "paid without payment date" cannot be tested.

**The date problem (most important finding).** Text dates are day-first. Many other cells are real
Excel dates that were evidently read month-first (3 Nov became 11 March). Read as stored, 467 rows
have an invoice before booking and 150 a payment before invoice. A cell is swapped only if the result
falls inside the months proven by unambiguous text dates. Where both readings are possible and only
the stored one gives a normal booking-to-invoice gap, the stored one is kept. Branches should confirm
against source systems.

**Judgement calls to review:** correcting Pune's zone (132 rows say West, 7 raw rows say North, and the
same salespeople work both); treating "Priya N" and "Rahul S" as Priya Nair and Rahul Sharma.

Full report: the **Data Quality Report** page, or `python scripts/generate_report.py`.

## 5. Currency conversion

The dataset supplies **no exchange rates**. Defaults are reference rates, **not approved by SAR**:

| Currency | INR | Basis |
|---|---|---|
| USD | 91.9952 | ECB 15 Dec 2026: EUR/INR 98.7385 ÷ EUR/USD 1.0733 |
| AED | 25.0498 | USD rate ÷ 3.6725 (AED peg) |

[ECB source](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261215.pdf).
One rate per currency is applied to both revenue and cost. Change rates in Methodology & Settings
(session only) or with `FX_USD`, `FX_AED`, `FX_DATE`, `FX_SOURCE`, `FX_APPROVED`. If a rate is
missing, affected INR totals show as "—" and are never partially summed.

## 6. Before and after cleaning (at the reference rates)

| | Before | After | Change |
|---|---|---|---|
| Revenue (INR) | 374,661,400 | 364,517,409 | −10,143,991 |
| Gross profit (INR) | 53,628,024 | 51,821,292 | −1,806,732 |

The change is exact duplicates (revenue −7,789,791; GP −1,557,532) and cancelled jobs
(revenue −2,354,200; GP −249,200). Excluding the 9 suspected keying errors as well would give revenue
354,176,409 and GP 54,100,782.

**Rankings depend on the suspected errors.** As recorded, Karan Mehta leads gross profit (INR 73.0 lakh)
and South leads zones. Without the 9 suspect jobs, Vikas Gupta leads (INR 32.3 lakh) and West leads.
Confirm these jobs with the branches before using either ranking.

## 7. KPI definitions

| KPI | Definition | Full dataset |
|---|---|---|
| Total revenue | Σ revenue in INR, cancelled excluded | ₹36.45 Cr |
| Gross profit | Σ (revenue − cost) in INR | ₹5.18 Cr |
| GP % | Total GP ÷ total revenue (weighted) | 14.22% |
| Jobs | Unique job numbers, cancelled excluded | 1,385 |
| Payment days | Mean(payment − invoice), valid paid invoices | 42.7 (449 invoices) |

- **Unpaid > 60 days:** invoiced more than 60 days before the as-of date and not paid by it. The as-of
  date defaults to the latest invoice/payment date (15 Dec 2026), giving 175 jobs. It can be changed.
- **Month:** booking month.
- Invalid or blank dates are left out of date-based measures, not filled.

## 8. Supabase setup

1. Create a project at supabase.com.
2. In the SQL editor run `supabase/schema.sql`, then `supabase/rls_policies.sql`.
3. Authentication settings: turn **off** public sign-up. Add each salesperson under Authentication → Users.
4. Optionally set names and a manager role (SQL editor):

```sql
update auth.users set raw_user_meta_data = coalesce(raw_user_meta_data,'{}') || '{"full_name":"Priya Nair"}'
 where email = 'priya@example.com';
update auth.users set raw_app_meta_data = coalesce(raw_app_meta_data,'{}') || '{"role":"manager"}'
 where email = 'lead@example.com';
```

5. Set `SUPABASE_URL` and `SUPABASE_ANON_KEY` (anon/publishable key only, **never service_role**).

**Schema `enquiries`:** `id uuid`, `customer`, `contact`, `mode`, `origin`, `destination`,
`expected_volume`, `follow_up_date date`, `stage`, `salesperson_id uuid → auth.users`,
`salesperson_name`, `created_at`, `updated_at`.

**Authentication and access.** The CRM page signs the user in with Supabase Auth and queries with their
token. `salesperson_id` defaults to `auth.uid()` and a trigger stops it changing. RLS lets a salesperson
read and write only their own rows. A `manager` (set in `app_metadata`, which users cannot edit) can
read all rows but not change others'. For production, add SSO or MFA, password reset and audit logging.
A login lasts for one browser session; a page refresh asks again.

Without Supabase the CRM uses a local SQLite file and says so on screen. That is **not** permanent on
Streamlit Cloud.

## 9. Environment variables

See `.env.example`: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `APP_PASSWORD`, `SAR_DATA_PATH`,
`SQLITE_PATH`, `FX_USD`, `FX_AED`, `FX_DATE`, `FX_SOURCE`, `FX_APPROVED`.

## 10. Tests

```bash
pytest
```

Result at time of writing: **47 passed** on Python 3.13 with the dataset in `data/`
(app tests are skipped without it). `tests/rls_check.sql` checks the schema and policies on an empty
local Postgres with stand-in auth functions; it passed on PostgreSQL 16. Tested on a live Supabase project: add and edit work, and a second user cannot see the first user's enquiries. Delete on the live project and manager access were not tested.

## 11. Deploy to Streamlit Community Cloud

1. Create a **private** GitHub repository, then:

```bash
git init && git add . && git commit -m "SAR Logistics Intelligence"
git branch -M main
git remote add origin <YOUR_REPO_URL>
git push -u origin main
```

2. Dataset (git-ignored because it is company data). Either `git add -f "data/AI Product Engineer Intern
   Assignment Dataset.xlsx"` in the private repo, or leave it out and upload it in the app sidebar.
3. On share.streamlit.io create an app from the repo, main file `app.py`, and choose Python 3.11 or 3.12.
4. Under Secrets add:

```toml
APP_PASSWORD = "choose-a-strong-one"
SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
SUPABASE_ANON_KEY = "your-anon-key"
```

A public URL exposes customer names and financials to anyone who has it, so set `APP_PASSWORD` and give
the reviewer the password separately.

## 12. Limitations and trade-offs

- Exchange rates are reference values, and one rate covers all dates.
- Date repair is inferred from the data; 14 booking dates have nothing to confirm them.
- The 9 suspected keying errors materially affect GP and need branch confirmation.
- No invoice amount or partial payments exist, so unpaid exposure uses job revenue.
- Only about three booking months, so trends say little about seasonality.
- The dataset is re-read from a file; there is no shipment database or upload history.
- `APP_PASSWORD` is a simple shared gate without rate limiting.

## 13. With one more week

Test delete, manager access and persistence on the live Supabase project; load shipments into Postgres with incremental imports;
a branch correction workflow that records approved fixes; transaction-date exchange rates;
role-based access for the dashboard; follow-up reminders by email.
