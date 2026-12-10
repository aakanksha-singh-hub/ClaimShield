# Sources

All accessed 9 Dec 2026. Raw files are kept in `raw/` (gitignored) and are **not** redistributed. We release
only extracted parameters, clause numbers and short clause excerpts (see `policies/*.yaml`), with a link back to
the insurer's public PDF. SHA-256 prefixes of every download are in `sources/download_log.md`.

## Policy wordings (primary basis for every verdict)

| Policy YAML | Insurer / product | UIN / version | URL | Used for |
|---|---|---|---|---|
| `sbig_as` | SBI General, Arogya Sanjeevani | see YAML | https://content.sbigeneral.in/uploads/17e307c5769542a8b05d3f969bcbd9a6.pdf | room/ICU caps, Note 2 proportionate clause, co-pay, sub-limits, waiting periods |
| `abhi_as` | Aditya Birla Health, Arogya Sanjeevani | see YAML | https://www.adityabirlacapital.com/healthinsurance/assets/pdf/new_updated_pdf/Arogya-Sanjeevani-PW_030325.pdf | same |
| `iffco_as` | IFFCO-Tokio, Arogya Sanjeevani | see YAML | https://www.iffcotokio.co.in/content/dam/iffcotokio/iffco-pdf/policy-wordings-arogya-sanjeevani-policy.pdf | same |
| `bajaj_as` | Bajaj General, Arogya Sanjeevani (group wording, 2021) | see YAML | https://bajajallianz.com/download-documents/health-insurance/Health-PW/Arogya-Sanjeevani-Policy_PW.pdf | same |
| `usgi_as` | Universal Sompo, Arogya Sanjeevani | see YAML | https://www.universalsompo.com/assets/file/arogya-sanjeevani-insurance/arogya-sanjeevani-policy-wordings.pdf | same (**held out of training**) |
| `nic_as` | National Insurance, Arogya Sanjeevani (hosted by Bank of Baroda) | see YAML | https://Www.Bankofbaroda.In/-/media/Project/BOB/CountryWebsites/India/pdfs/1-asp-n-policy-wordings-09-10.pdf | same |
| `nia_mediclaim` | New India Assurance, New India Mediclaim | NIAHLIP23187V052223 (cross-checked with V08 2024-25 mirror) | https://www.newindia.co.in/assets/docs/know-more/health/new-india-mediclaim-policy/PolicyClauseNewIndiaMediclaimPolicy(NIAHLIP23187V052223).pdf | defined associate medical expenses, differential-billing exception, zone co-pay, no-proportionate-deduction rider |
| `oic_mediclaim` | Oriental Insurance, Mediclaim Insurance Policy (broker mirror) | see YAML | https://ditto-partners.s3.ap-south-1.amazonaws.com/Oriental+Insurance/Mediclaim+Insurance+Policy-Policy+Wording.pdf | own AME list, voluntary co-pay, ENT/2-year waiting lists (**held out of training**) |

Not used (sites refuse automated download; optional manual save): Go Digit, ICICI Lombard and Royal Sundaram
Arogya Sanjeevani wordings. SBI General's second document (`sbig_doc2.pdf`) is the micro-insurance variant and
was read for cross-checking only.

## Regulation (regulatory-note layer only)

| Document | Status in ClaimShield | URL |
|---|---|---|
| IRDAI/HLT/REG/CIR/151/06/2020 (11 Jun 2020), norms on proportionate deductions, final text paras 4, 6, 7, 8 | `status: unverified-current`: the 29 May 2024 Master Circular supersedes circulars listed in its Annexure-6, which we have not seen. Used **only** for regulatory notes and conflict findings, never as the primary basis for an "invalid" verdict | TaxGuru reproduction (final text): https://taxguru.in/?p=725992 ; earlier draft (17 Mar 2020, omits consumables), cross-check only: https://taxguru.in/corporate-law/modified-guidelines-product-filing-health-insurance-business-norms-proportionate-deductions.html |
| IRDAI Master Circular on Health Insurance Business, IRDAI/HLT/CIR/PRO/84/5/2024 (29 May 2024) | Ch. I para 17(b) (partial disallowance must reference specific policy terms) is cited in grievance drafts; para 20 (awards honoured within 30 days, else Rs 5,000/day) in the model card. Contains no proportionate-deduction clause | https://mail.caalley.com/irda24/Master_Circular_on_Health_Insurance_Business_29052024.pdf (mirror of the IRDAI copy) |
| IRDAI standard list of non-payable items (Lists I-IV), as annexed to each policy wording | Subset encoded in `src/claimshield/nonpayable.py`; each policy YAML records which annexure it references | from the policy wordings above |

## Insurance Ombudsman awards (real-world test set)

Public compilations from the Council for Insurance Ombudsmen (cioins.co.in):

| File | Period / centres | URL |
|---|---|---|
| General insurance mediclaim awards, Apr-Sep 2015 | Ahmedabad, Bhubaneswar, Delhi, Guwahati | https://www.cioins.co.in/GIC/mediclaim/GENERAL_INSURANCE_MEDICLAIM_APRIL_2015TOSEPT-2015.pdf |
| Mediclaim Book 17 | 2012-13, Chennai and others | https://www.cioins.co.in/GIC/mediclaim/Mediclaim-Book17.pdf |
| Mediclaim Book 18 | 2012-13, Delhi, Kolkata and others | https://www.cioins.co.in/GIC/mediclaim/Mediclaim-Book18.pdf |
| Individual Mediclaim - General | 2015-16, Ahmedabad and others | https://www.cioins.co.in/GIC/mediclaim/Individual%20Medicalim%20-%20Gen.pdf |

The 2021-23 monthly compilations (`AwardsMonthwise/...`) now return 404, and the Wayback Machine CDX API
rate-limited every request (HTTP 429) on 9 Dec 2026, so the test set uses the 2012-16 books above. Those awards
predate the 2020 circular, so they test the policy-wording layer only. 886 award segments were split
automatically (`src/claimshield/awards/segment.py`). The 77 candidates with deduction amounts and a decision were
read by hand, and 35 cases with head-wise deductions became `data/awards/` (see `scripts/05_awards_testset.py`).
Pseudonymisation: no names, addresses, policy or complaint numbers, dates or hospital names are kept; insurer
names are kept because the insurers are public companies and are the parties whose wording is being applied.

## Bill amounts

Synthetic bill line amounts are sampled from ranges set in `src/claimshield/generator.py`. They are plausible
private-hospital ranges, chosen so that room-rent caps from 1% to 2% of a Rs 2-10 lakh sum insured bind in some
cases and not in others. They are not taken from a tariff schedule; only the ratios and the rules matter for the
labels.
