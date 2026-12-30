# SAR Group - Data Quality Report

Raw rows: 1,530. Cleaned rows: 1,500. Excluded rows: 30. Unique job numbers: 1,500.

## Exchange rates

1 USD = INR 91.9952, 1 AED = INR 25.0498
Effective 2026-12-15. Source: ECB euro reference rates of 15 Dec 2026 (EUR/USD 1.0733, EUR/INR 98.7385), crossed to USD/INR; AED derived from the 3.6725 AED per USD peg.
**These are reference rates, not approved by SAR Group.**

## Financial impact of cleaning

| Measure | Before | After | Change |
|---|---|---|---|
| Total revenue | INR 374,661,400 | INR 364,517,409 | INR -10,143,991 |
| Total gross profit | INR 53,628,024 | INR 51,821,292 | INR -1,806,732 |

### Bridge

| Step | Revenue | Gross profit |
|---|---|---|
| Raw source (every row, as recorded) | INR 374,661,400 | INR 53,628,024 |
| Less: exact duplicate rows | INR -7,789,791 | INR -1,557,532 |
| Less: cancelled jobs | INR -2,354,200 | INR -249,200 |
| Cleaned operational total | INR 364,517,409 | INR 51,821,292 |

**Sensitivity:** 9 jobs look like keying errors. They are kept in the figures above. Without them revenue is INR 354,176,409 and gross profit INR 54,100,782.

## Issues found

### Dates stored as DD/MM/YYYY text (mixed formats)

- Records affected: 1313
- Action: Corrected
- Reason: Parsed day-first into real dates; the meaning is unambiguous.
- Return to branch: No

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR27435 | booking_date | 15/11/2026 | 2026-11-15 |
| SAR27047 | invoice_date | 19/11/2026 | 2026-11-19 |
| SAR26593 | invoice_date | 15/10/2026 | 2026-10-15 |

### Excel date cells with day and month swapped

- Records affected: 953
- Action: Corrected
- Reason: Reading as stored puts dates outside the data period. Swapping restores it.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR27047 | booking_date | 2026-03-11 | 2026-11-03 |
| SAR26593 | booking_date | 2026-11-10 | 2026-10-11 |
| SAR27460 | booking_date | 2026-05-10 | 2026-10-05 |

### Amounts in USD or AED

- Records affected: 120
- Action: Converted
- Reason: One configured rate per currency applied to both revenue and cost.
- Return to branch: No

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR27127 | currency | AED | INR (at configured rate) |
| SAR27341 | currency | USD | INR (at configured rate) |
| SAR26690 | currency | AED | INR (at configured rate) |

### Salesperson name spelling variations

- Records affected: 34
- Action: Corrected
- Reason: Only one full name in the same branch matches, so identity is unambiguous.
- Return to branch: No

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR27221 | salesperson | priya nair | Priya Nair |
| SAR27250 | salesperson | priya nair | Priya Nair |
| SAR27063 | salesperson | priya nair | Priya Nair |

### Exact duplicate rows

- Records affected: 30
- Action: Excluded
- Reason: Every field matches an earlier row, so counting it would double revenue.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR26094 | all | duplicate row | - |
| SAR27221 | all | duplicate row | - |
| SAR26793 | all | duplicate row | - |

### Negative gross profit

- Records affected: 20
- Action: Preserved and flagged
- Reason: Loss-making jobs are real business exceptions until proven otherwise.
- Return to branch: No

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR27207 | revenue/cost | INR 121,970.00 / 144,520.00 | - |
| SAR26082 | revenue/cost | INR 112,340.00 / 128,030.00 | - |
| SAR26362 | revenue/cost | INR 459,550.00 / 546,440.00 | - |

### Delivered jobs without an invoice date

- Records affected: 18
- Action: Flagged
- Reason: Possible revenue leakage; the branch must raise or record the invoice.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR26291 | invoice_date | (blank) | - |
| SAR27046 | invoice_date | (blank) | - |
| SAR27056 | invoice_date | (blank) | - |

### Ambiguous date with no invoice to confirm it

- Records affected: 14
- Action: Flagged
- Reason: Both readings fall in the data period; the file-wide swap rule is applied.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR27285 | booking_date | 2026-10-11 | 2026-11-10 |
| SAR26698 | booking_date | 2026-09-10 | 2026-10-09 |
| SAR27084 | booking_date | 2026-09-11 | 2026-11-09 |

### Cancelled jobs carrying revenue or cost

- Records affected: 10
- Action: Excluded from financials
- Reason: A cancelled shipment earns nothing; the values are kept for audit.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR26655 | revenue/cost | INR 291,340.00 / 260,610.00 | - |
| SAR26178 | revenue/cost | INR 432,920.00 / 394,210.00 | - |
| SAR27256 | revenue/cost | INR 370,750.00 / 334,510.00 | - |

### Suspected keying error (revenue or cost about 10x the other)

- Records affected: 9
- Action: Flagged
- Reason: Looks like an extra digit, but the true value is unknown, so it is not altered.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR26703 | revenue/cost | INR 1,344,200.00 / 125,760.00 | - |
| SAR27487 | revenue/cost | INR 5,445,100.00 / 492,510.00 | - |
| SAR26691 | revenue/cost | INR 494,460.00 / 3,771,900.00 | - |

### Invoice dated before booking

- Records affected: 8
- Action: Flagged
- Reason: The sequence is impossible but the correct date is unknown.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR26205 | invoice_date | booked 2026-09-08, invoiced 2026-09-03 | - |
| SAR27164 | invoice_date | booked 2026-09-12, invoiced 2026-09-05 | - |
| SAR27450 | invoice_date | booked 2026-10-16, invoiced 2026-10-07 | - |

### Branch assigned to the wrong zone

- Records affected: 6
- Action: Corrected
- Reason: At least 90% of the branch's rows use one zone, and its salespeople belong to it.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR26851 | zone | North | West |
| SAR26002 | zone | North | West |
| SAR26989 | zone | North | West |

### Date interpretation resolved by booking/invoice sequence

- Records affected: 3
- Action: Flagged
- Reason: Both readings are possible; the one giving a normal invoice lag is used.
- Return to branch: Yes

| Job | Field | Original | Corrected |
|---|---|---|---|
| SAR26230 | booking_date | 2026-10-09 | 2026-09-10 |
| SAR27129 | booking_date | 2026-10-09 | 2026-09-10 |
| SAR26341 | booking_date | 2026-10-11 | 2026-11-10 |

## Checks that found no records

- Unreadable dates
- Conflicting duplicate job numbers
- Missing required values
- Missing or unknown currency
- Invalid status, mode or direction
- Extra whitespace or inconsistent letter case
- Payment dated before invoice
- Zero revenue or cost on an active job
- Non-numeric or negative revenue/cost
- Payment recorded without an invoice

Not testable: 'paid jobs without payment dates'. The file has no Paid status; a blank payment date is treated as unpaid.
