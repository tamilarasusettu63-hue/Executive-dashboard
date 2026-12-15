> **Summary:** A one-page executive dashboard that leads with the answer, supports it with three charts, and ends with recommendations, built on the sales warehouse from Lesson 45.
> **Finding:** Only 48% of ₹16.14 lakh ordered became revenue. Recovering 25% of cancellations, refunds and pending orders is worth about ₹2.11 lakh (+27%).

# Executive Sales Dashboard

## 1. Goal
Present findings so a decision maker can act in under two minutes: bottom line first, then evidence, then what to do. A reviewer can check it by opening `executive_dashboard.html` and confirming every figure traces back to the warehouse.

## 2. What the dashboard shows
| Section | Purpose |
|---|---|
| **Bottom line** | The answer in three sentences, with ₹ impact |
| **4 KPI tiles** | Revenue, realisation rate, leakage, average order |
| **Chart 1: Where the money goes** | Order value by status (completed, pending, cancelled, refunded) |
| **Chart 2: Trend** | Monthly completed revenue, flat across the year |
| **Chart 3: Categories** | Revenue and leakage rate per product category |
| **Impact table** | What recovering 25% of losses is worth |
| **Limitations and assumptions** | What the analysis cannot show |
| **Recommendations and next steps** | Actions with expected value |

Each chart title states the takeaway ("Home leaks the most (39%)") instead of just naming the chart, and each has a one-line "So what".

## 3. Key findings
- **48%** of order value becomes revenue (₹7.69 lakh of ₹16.14 lakh).
- **₹5.64 lakh (35%)** is lost to cancellations and refunds; **₹2.81 lakh (17%)** is stuck in pending.
- Monthly revenue is **flat** (H2 is 1.9% below H1), so growth must come from fixing leakage.
- Leakage is **33–39% in every category**, so it is a company-wide process problem, not one weak product.
- **Scenario:** recovering 25% of leakage and pending orders adds **₹2.11 lakh (+27%)** without a single new customer.

## 4. How it follows the lesson
| Lesson point | Where it appears |
|---|---|
| Lead with the answer (BLUF) | Dark "Bottom line" box at the top |
| 2–3 key charts | Exactly three, each with an action title |
| Impact in business terms | ₹ lakh and % throughout, plus the impact table |
| State limitations | Dedicated section with six assumptions |
| End with recommendations | Five actions with owners' value in ₹ |

## 5. How to run
Requires Python 3.9+, no packages.
```bash
python build_dashboard.py     # reads data/warehouse.db, writes executive_dashboard.html
```
Open `executive_dashboard.html` in any browser. It is one self-contained file (no internet needed), works on mobile, supports dark mode, and prints cleanly to PDF (Ctrl+P).

## 6. Design decisions
- **Nothing typed by hand:** every number and chart is computed from `warehouse.db`, so rerunning after a new pipeline load refreshes the whole dashboard.
- **Inline SVG charts** keep the file portable and dependency-free.
- **Restrained colour:** green for good, red for loss, one brand blue for everything else, so colour carries meaning.
- **Scenarios are labelled** as assumptions, not forecasts.

## 7. Limitations
Sample dataset covering one year; prices assumed to be ₹; revenue not profit (no cost data); no status dates or refund reasons; 11% of revenue has no country; 8 rows rejected by the ETL are excluded.

## 8. What I learned
A dashboard is an argument, not a data dump. Writing the bottom line first forced me to decide what mattered, and writing the limitations made me trust my own numbers more. I also caught a wording mistake where I called one lever "the biggest" when another was larger, so I now check each claim against the data.

## 9. Next steps
Add cost data for margin, track the metrics monthly to show whether leakage is falling, add cohort and customer-level views, and rebuild in Power BI or Tableau for interactive filtering.

## Files
```
executive_dashboard.html    the dashboard (open this)
dashboard_full_page.png     screenshot for sharing
build_dashboard.py          builds the dashboard from the warehouse
data/warehouse.db           sales warehouse from Lesson 45
```
