# Student Feedback Intelligence

Turns written course reviews into themes, sentiment and supporting quotes, so a course team can see what students raise and read the comments behind it.

Databricks, PySpark, Delta tables, LLM extraction, scikit-learn, Power BI

![Student feedback overview](images/Overview.png)

## 1. The problem

Course teams receive more written feedback than they can read. A star rating says *how* students feel, not *why*, and an AI summary is hard to trust if nobody can trace it to real comments.

**Questions**

- Which teaching and learning topics come up most, and which attract the most negative comments?
- Which exact comments support each finding?
- Can a small, cheap model reproduce the LLM's labels?

## 2. The data

[Course Reviews on Coursera](https://www.kaggle.com/imuhammad/course-reviews-on-coursera) (Kaggle): one file of reviews with rating and date, and one of course details. It is a historical snapshot, not a live feed.

The report shown here covers **2,105 processed reviews from 414 courses**. The raw data is not included in this repository.

```mermaid
flowchart LR
    A["CSV files"] --> B["Bronze<br/>raw records"]
    B --> C["Silver<br/>clean reviews"]
    C --> D["LLM<br/>themes and quotes"]
    D --> E["Gold<br/>reporting tables"]
    E --> F["Power BI"]
    E --> G["Baseline model"]
    G --> F
```

## 3. Data cleaning

**Bronze (`01_ingest_bronze`)** stores the raw records. Each review gets an ID built from its content, so running the job twice does not create duplicates.

**Silver (`02_clean_silver`)**

- tidies spacing in review text and course IDs;
- converts ratings to numbers and dates from three formats;
- replaces email addresses and web links with `[EMAIL]` and `[URL]`;
- adds the course name and institution.

Pattern matching removes common personal details but is not full anonymisation.

## 4. Data validation

| Stage | Check | If it fails |
|---|---|---|
| Bronze | Required columns exist | Stops |
| Bronze | One set of details per course | Stops |
| Silver | Has a course, a rating from 1 to 5, and at least 5 characters | Kept in a separate quality table, not used |
| Silver | Date can be read | Counted and excluded from time charts |
| LLM | Response matches the required structure | Stops |
| Gold | Theme and sentiment are on the allowed list | Excluded |
| Gold | **The quote appears word for word in the review** | Excluded |

The last check stops invented quotes from reaching the report. It does not prove that the quote supports the theme.

## 5. Modelling

**Theme extraction.** `databricks-gpt-oss-120b` reads each review and returns one or more of eight themes, each with a sentiment and an exact quote. Results are saved by prompt version, so only new reviews are sent to the model.

**Baseline.** TF-IDF with one-vs-rest Logistic Regression learns to copy the LLM's labels. Courses are kept entirely in training or testing.

| Theme | Precision | Recall | F1 | Test reviews |
|---|---:|---:|---:|---:|
| General feedback | 0.84 | 0.86 | 0.85 | 73 |
| Teaching clarity | 0.49 | 0.66 | 0.56 | 35 |
| Learning materials | 0.54 | 0.48 | 0.51 | 31 |
| Workload and pacing | 0.50 | 0.29 | 0.36 | 14 |
| Assessment | 0.33 | 0.43 | 0.38 | 7 |
| Feedback and support | 0.00 | 0.00 | 0.00 | 4 |
| Other | 1.00 | 0.25 | 0.40 | 4 |
| Accessibility and platform | 0.00 | 0.00 | 0.00 | 1 |
| **Overall, 99 reviews** | | | **Micro-F1 0.647 · Macro-F1 0.382** | |

**What this means**

- **These scores show agreement with the LLM, not accuracy.** No person has labelled the reviews yet, so the LLM's own accuracy is unknown.
- The baseline handles general praise well, but not specific themes, which are the useful ones. It cannot replace the LLM yet.
- Themes with fewer than about 10 test reviews are too small to judge.

## 6. The final product

A three-page Power BI report:

1. **Overview:** themes, sentiment, ratings and review volume
2. **Evidence:** filter to a theme and read the quotes beside the full comments
3. **Model evaluation:** the scores above

![Feedback evidence](images/Evidence.png)
![Model evaluation](images/Model.png)

**Example finding:** assessment appears in 187 reviews, and 45% of those are negative. For general feedback the figure is about 1%.

## Run it

You need a Databricks workspace with Unity Catalog and access to the LLM endpoint.

1. Run `00_setup`.
2. Upload the two CSV files to `/Volumes/workspace/feedback_bronze/feedback_files/`.
3. Run notebooks `01` to `04` in order, starting with a small `BATCH_SIZE` in `03`.
4. Run `05` and `06` for the baseline experiment.
5. Connect Power BI to the `feedback_gold` tables.

**Automation.** `databricks.yml` defines a daily job that runs `01 → 02 → 03 → 04`, with each step waiting for the last. It is written and checked for structure but has not been deployed yet, so its schedule is paused. GitHub Actions checks the notebooks, theme lists and job definition on every push.

```text
notebooks/           00 setup, 01 to 04 pipeline, 05 to 06 experiment
databricks.yml       scheduled job definition
images/              report screenshots
tests/               checks that run without Databricks
```

## Limitations and next steps

- Have people label a sample. This is the most important next step.
- Collect more examples of rare themes.
- Deploy the job, and refresh Power BI only after it succeeds.
- Coursera reviews differ from university surveys, so findings do not transfer directly.

**Author:** Agnes Jeni Makay · [LinkedIn](https://www.linkedin.com/in/agnes-makay) · [Portfolio](https://nesaugust.github.io/)
