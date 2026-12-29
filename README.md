# campaign-rule-learning

**LLM-assisted rule learning for extracting campaign and promotion information from e-commerce product pages.**

Graduation project – Tekirdağ Namık Kemal University, Çorlu Faculty of Engineering, Department of Computer Engineering.

| | |
|---|---|
| **Students** | Şevval Özer · Elif Nur Görmez |
| **Advisor** | Prof. Dr. Erdinç Uzun |
| **Term** | 2026–2027 |

---

## Problem

Most web extraction systems focus on fields that appear on every product page, such as the product name and the regular price. Promotion details are different: a discounted price, a struck-through old price, a basket discount, a coupon or a free-shipping condition appear only on some products, or only during certain periods. Fixed rules tend to miss them, and the extracted data then misrepresents the actual price and campaign conditions.

## Approach

Instead of sending every page to a large language model (LLM), the system learns **reusable extraction rules** (CSS / XPath, with Regex for value validation) from a small number of example pages. The rules are then applied locally to the other pages of the same site, **without an LLM call per page**. When a rule produces empty, inconsistent or suspicious output, the system first tries a local repair and, only if that fails, re-learns the rule with the LLM from a new example.

```
HTML + labels ─► [M1 Loader] ─► [M2 LLM Rule Learner] ─► [M4 Rule Store]
[M4 Rule Store] ─► [M3 Local Rule Engine] ─► [M5 Validator] ─► JSON output ─► [M7 Evaluation]
[M5] ─ suspicious ─► [M6 Repair / Re-learning Manager]
                       ├─ Level 1: local re-search / repair (no LLM) ─► [M4]
                       └─ Level 2: re-learning with the LLM ([M2])   ─► [M4]
```

### Compared methods

All methods share the same loader (M1), validator (M5) and evaluation module (M7); they differ only in the extractor layer.

1. **Fixed CSS/XPath rules** – written by hand using only the learning examples
2. **Per-page LLM** – every page sent to the model with the same JSON schema
3. **Rules learned from examples** – few-shot rule generation, applied locally
4. **Proposed hybrid** – learned rules + local engine + validation + re-learning

### Evaluation

Outputs are compared with manually labelled ground truth. Metrics: precision, recall and F1 per field (reported with support counts, price fields and sparse fields in separate tables), correct-price rate, rule operability, processing time per page, number of LLM calls and token / API cost. Rule-change detection is evaluated on before/after HTML snapshots. No accuracy, speed or cost gain is assumed before it is measured.

## Results

Learned CSS rules (k = 3 example pages per layout) applied locally, with no LLM call, to the remaining pages. Duplicate pages are removed. Sites not used during development:

| Field (F1) | Layouts with a rule (554 pages) | End to end (580 pages) |
|---|:---:|:---:|
| Product name | 0.900 | 0.879 |
| Current price | 0.983 | 0.978 |
| Old price | 0.995 | 0.948 |
| Basket price | 0.991 | 0.828 |
| Campaign text | 1.000 | 0.972 |
| **All fields** | **0.954** | **0.928** |

*End to end* counts layouts for which no valid rule was produced as misses. Reproduce with `python scripts/toplu_olcum.py --paket <page package>`; the page package is not redistributed.

**Limitations:** single LLM run; layouts with three or fewer pages have no test pages; one collected site (vestel.com.tr) has no learned rules yet; campaign text is weak on the development sites (F1 0.575).

## Demo

```bash
pip install -r requirements.txt
python demo_app.py          # http://localhost:5000
```

The repository ships one fictional sample page so the demo runs without any site data. Live rule learning needs `GEMINI_API_KEY`.

## Tests

```bash
python -m unittest discover tests
```

## Repository structure

```
campaign-rule-learning/
├── config/            # fixed-rule baseline (learning examples only)
├── data/
│   ├── html/<date>/   # raw HTML snapshots, one folder per weekly download
│   ├── labels/        # ground-truth labels (JSON, one file per page)
│   ├── labels_ikinci/ # blind second labelling for agreement
│   ├── meta.csv       # URL, download time, HTTP status
│   ├── split.json     # locked learning / validation / test split
│   └── urun_listesi.csv
├── docs/              # site selection, permission records, page structure,
│                      # labelling guide, architecture, error handling, ...
├── schemas/           # JSON Schema for labels and system output
├── scripts/           # download, label checks, statistics, agreement
├── src/               # system modules (M1–M7)
├── tests/             # unit tests (e.g. price parsing)
└── results/           # experiment outputs and logs
```

## Data and ethics

- Development started on one site (idefix.com; `robots.txt` and terms copies in `docs/izin/`) and was extended to multiple sites through the WebRuleBench page package.
- Requests are sequential with at least 3 seconds between them and an identifying User-Agent.
- Each page is downloaded once per snapshot and all experiments run on the local copy.
- No personal data is collected. The data is used only for this academic prototype.
- The same product pages are re-downloaded weekly to capture changing campaigns over time.

## Getting started

```bash
git clone https://github.com/codebysevval/campaign-rule-learning.git
cd campaign-rule-learning
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Before downloading pages, set your contact e-mail in the `USER_AGENT` value of `scripts/download_pages.py`.

```bash
python scripts/download_pages.py      # download the URL list into data/html/<date>/
python scripts/check_labels.py        # check label files
python scripts/check_format.py        # validate labels against the JSON schema
```

## Team

- **Elif Nur Görmez** – data pipeline: site selection, access checks, DOM analysis, sampling, labelling
- **Şevval Özer** – system architecture and modules, JSON schema, error handling and final checks

## References

1. Huang, W. et al. (2024). AutoScraper: A Progressive Understanding Web Agent for Web Scraper Generation. *Proceedings of EMNLP 2024*, 2371–2389. https://doi.org/10.18653/v1/2024.emnlp-main.141
2. Huang, J., & Song, J. (2025). Automatic XPath generation agents for vertical websites by LLMs. *Journal of King Saud University – Computer and Information Sciences*, 37(1), 74. https://doi.org/10.1007/s44443-025-00071-w
3. Lerman, K., Minton, S., & Knoblock, C. A. (2003). Wrapper Maintenance: A Machine Learning Approach. *JAIR*, 18, 149–181. https://doi.org/10.1613/jair.1145
4. Nielandt, J. et al. (2014). Wrapper Induction by XPath Alignment. *KDIR 2014*, 492–500. https://doi.org/10.5220/0005124504920500
5. Meng, X., Hu, D., & Li, C. (2003). Schema-guided wrapper maintenance for web-data extraction. *WIDM '03*, 1–8. https://doi.org/10.1145/956699.956701
6. Ortona, S. et al. (2016). Joint repairs for web wrappers. *ICDE 2016*, 1146–1157. https://doi.org/10.1109/ICDE.2016.7498320
7. Uzun, E., & Sevinç, B. WebRuleBench. https://github.com/erdincuzun/WebRuleBench · https://doi.org/10.5281/zenodo.23142233
