# New Jersey court deadline evidence

**Collected December 27, 2026 UTC. No filing date has been calculated.**
The [extraction record](src/nj_court_deadlines/data/passages.json) contains ten
passages from eight publications and seven directory records. Each record
includes the official URL, retrieval time and SHA-256 of the downloaded body.
Excerpts normalize whitespace. For PDFs the locator counts pages from one.
For HTML it refers to the response source line, which can change between loads.

## What the publications say

| Topic | Source and locator | Period and event described | Review needed |
| --- | --- | --- | --- |
| OPRA denial | [P.L. 2024, c. 16, §3, p. 12](https://pub.njleg.gov/bills/2024/PL24/16_.PDF#page=12) and [GRC copy of 47:1A-6](https://www.nj.gov/grc/laws/act/) | Within 45 days of the date of denial | The requester must be accurately identified by name. The passage gives alternative routes through Superior Court or the Government Records Council. Check exclusions and when denial occurred. |
| Appeal of a GRC decision | [P.L. 2024, c. 16, §4, p. 15](https://pub.njleg.gov/bills/2024/PL24/16_.PDF#page=15), [GRC copy of 47:1A-7](https://www.nj.gov/grc/laws/act/) and [GRC FAQ, Step 9](https://www.nj.gov/grc/public/faqs/) | Within 45 days from rendition of the decision. The FAQ specifies calendar days. | This concerns an Appellate Division appeal. A separate request to the agency for reconsideration has its own procedure. No tolling conclusion follows. |
| Labor Board of Review | [Right to Further Appeal](https://www.nj.gov/labor/myunemployment/appeals/boardofreview/) | Written appeal within 45 days of mailing of the final Board decision | Check the decision and mailing record. The administrative stages before the Board have separate deadlines. |
| Education Commissioner | [Decision 515-26, p. 2, footnote 1](https://www.nj.gov/education/legal/commissioner/2026/515-26.pdf#page=2) | The decision cites R. 2:4-1(b) and states that notice must be filed with the Appellate Division within 45 days from mailing. | The decision and mailing dates both read December 21, 2026. This is evidence about that decision only. |
| Foreclosure mediation | [P.L. 2019, c. 64, §4, p. 2](https://pub.njleg.gov/bills/2018/PL19/64_.PDF#page=2) and [NJHMFA program guidance](https://www.nj.gov/dca/hmfa/homeowners/foreclosure-prevention/) | The statute requires **no less than** 60 days following receipt of the complaint and summons. The agency says **within** 60 days after service unless a court orders mediation. | Preserve the two separate statements. Check the applicable rule, court orders, eligibility and certification. Neither passage establishes the time to answer. |
| Tax Court | [Division of Taxation ANJ-1, p. 3, option 2](https://www.nj.gov/treasury/taxation/pdf/pubs/sales/anj1.pdf#page=3) | The guide says the Tax Court must receive the appeal within 90 days of the determination date. | The publication is marked Rev. 10/16. Verify current law, tax type, notice and procedure. A protest to the agency is a different step. |

The OPRA enactment was approved June 5, 2024. Section 12 provides for effect
90 days after enactment. The GRC labels its text effective September 3, 2024.
The mediation act was approved April 29, 2019 and contains its own effective
date clause in section 9. These are enacted versions. No comprehensive
subsequent-amendment check or current applicability finding has been made.

## Original calculator coverage still missing

The [State Library judiciary directory](https://www.njstatelib.org/research_library/legal_resources/nj_legal_resources/judiciary/)
links to the [Judiciary rules index](https://www.njcourts.gov/attorneys/rules-of-court).
The Judiciary returned a 403 error page with no usable rule text. Its advertised
sitemap also returned 403. The [registry](src/nj_court_deadlines/data/sources.json)
lists leads whose individual rule identifiers and texts still require verification.

| Requested feature | Evidence needed before calculation |
| --- | --- |
| Counting and service | R. 1:3-1 and 1:3-3 in force for the event, including backward counting, short periods, weekends, closures and method of service |
| Motion schedule | R. 1:6-1 and 1:6-3, applicable exceptions, court and motion type, official motion-day calendar and case orders |
| Civil answer | R. 4:6-1, service facts, applicable exceptions and any order extending time |
| Reconsideration | R. 4:49-2, applicable service, order type and enlargement limits |
| General appeal | Full R. 2:4-1 and 2:4-3, category, finality, triggering event, tolling and possible extensions |
| All calendars | [Court-year order lead](https://www.njcourts.gov/sites/default/files/notices/2025/07/n250725d.pdf), [recess notice lead](https://www.njcourts.gov/notices/order-day-after-thanksgiving-2026-friday-november-27-2026-designated-a-court-recess-day), superseding orders, emergency closures and coverage of every year crossed |

The calculator remains disabled for all of these categories.
