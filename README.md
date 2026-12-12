# Behind Berkeley’s Policing Numbers

### STAT 159 Final Project · Fall 2026 · Team 13

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/UCB-stat159-f26/final-project-3-team-13/main)

[Live MyST site](https://ucb-stat159-f26.github.io/final-project-3-team-13/)

[Main report notebook](notebooks/Main_Report.ipynb) · [Author contributions and reflections](notebooks/Author_Contributions_and_Reflections.ipynb)

## Overview

A citywide crime count can show whether reported cases rose or fell. Understanding who experienced a search, how a welfare check ended, or where officers initiated encounters takes a closer look at individual records. We use four Berkeley Police Department datasets to investigate six questions.

| Analysis notebook | Research question | Data | Analyst |
| --- | --- | --- | --- |
| [01 · Use of force](notebooks/01_race_and_use_of_force.ipynb) | How do force levels vary by recorded race and by the reason officers gave for using force? | Use of force | Jackie Dai |
| [02 · Reported crime](notebooks/02_crime_decrease.ipynb) | How have reported cases changed since 2016, and which offenses and ZIP codes account for recent changes? | Crime | Jackie Dai |
| [03 · Traffic-stop searches](notebooks/03_stop_search_disparities.ipynb) | Within each traffic violation type, how often did officers search a person, by perceived race or ethnicity? | Stops | Jennifer Huang |
| [04 · Weekly calls and stops](notebooks/04_weekly_calls_and_stops.ipynb) | Which types of 911 calls track most closely with weekly counts of call-related stops? | Calls for service, stops | Jennifer Huang |
| [05 · Welfare checks](notebooks/05_welfare_check_disparities.ipynb) | How do recorded outcomes and stop duration vary by perceived race or ethnicity, housing status, and disability? | Stops | Diego Vanegas |
| [06 · Geographic alignment](notebooks/06_police_patrol_alignment.ipynb) | Do officer-initiated incidents, community calls, and reported crime concentrate in the same ZIP codes? | Calls for service, crime | Diego Vanegas |

## Key findings

1. **Use of force:** Level 1 was the most common force level for eight of the ten most frequently recorded reasons. When officers gave “Reported as Armed” as the reason, 82.1% of uses were classified as Level 2. [Force levels by reason](tables/01_force_levels_by_reason.csv)
2. **Reported crime:** Berkeley recorded 4,509 cases in the first half of 2026, down 2.9% from 4,646 in the same months of 2025. Over that period, misdemeanor theft under $950 rose from 899 to 991 cases. [Monthly counts](tables/02_crime_monthly_comparison.csv) · [Changes by offense](tables/02_crime_incident_type_changes.csv)
3. **Traffic-stop searches:** Among people stopped in vehicles, officers documented a person search for 4.89% of those perceived as Black/African American, 2.02% of those perceived as Hispanic/Latine(x), and 1.65% of those perceived as White. [Search counts and rates](tables/03_stop_search_rates.csv)
4. **Weekly calls and stops:** Across 123 weeks, most call types showed little association with call-related stop counts. For 95 of 104 call types, the Spearman correlation was between −0.20 and +0.20. [Weekly correlations by call type](tables/04_weekly_911_call_type_stop_correlations.csv)
5. **Welfare checks:** A psychiatric hold was recorded in 66.5% of welfare-check records with a disability label and 21.7% of records with the field blank. A blank field leaves disability status unknown. [Welfare-check outcomes](tables/05_disability_outcomes.csv)
6. **Geographic alignment:** Across nine Berkeley ZIP codes, areas with more community calls generally had more officer-initiated incidents (Spearman correlation 0.983). ZIP 94703 accounted for 1.50 times as large a share of officer-initiated incidents as of community calls. [Activity by ZIP code](tables/06_major_zip_activity.csv)

## Data

The four Berkeley Police Department CSV exports are in `data/`. Their data dictionaries list the source columns, describe what they record, and summarize observed values and missingness. Each analysis notebook documents its date range, eligibility rules, and data cleaning. [Berkeley Police Transparency Hub](https://bpd-transparency-initiative-berkeleypd.hub.arcgis.com/search)

| Dataset | Source CSV | Data dictionary |
| --- | --- | --- |
| Use of force | [use_of_force.csv](data/use_of_force.csv) | [use_of_force_dictionary.csv](data/data_dictionaries/use_of_force_dictionary.csv) |
| Reported crime | [crime.csv](data/crime.csv) | [crime_dictionary.csv](data/data_dictionaries/crime_dictionary.csv) |
| Police stops | [stop_data.csv](data/stop_data.csv) | [stop_data_dictionary.csv](data/data_dictionaries/stop_data_dictionary.csv) |
| Calls for service | [calls_for_service.csv](data/calls_for_service.csv) | [calls_for_service_dictionary.csv](data/data_dictionaries/calls_for_service_dictionary.csv) |

## Repository structure

```text
final-project-3-team-13/
├── README.md
├── .github/workflows/
│   └── deploy.yml                                 # Publishes the MyST site to GitHub Pages
├── data/
│   ├── calls_for_service.csv
│   ├── crime.csv
│   ├── stop_data.csv
│   ├── use_of_force.csv
│   └── data_dictionaries/                         # One data dictionary per source CSV
│       ├── calls_for_service_dictionary.csv
│       ├── crime_dictionary.csv
│       ├── stop_data_dictionary.csv
│       └── use_of_force_dictionary.csv
├── notebooks/
│   ├── Main_Report.ipynb                           # Report and synthesis across analyses
│   ├── Author_Contributions_and_Reflections.ipynb
│   ├── 01_race_and_use_of_force.ipynb
│   ├── 02_crime_decrease.ipynb
│   ├── 03_stop_search_disparities.ipynb
│   ├── 04_weekly_calls_and_stops.ipynb
│   ├── 05_welfare_check_disparities.ipynb
│   └── 06_police_patrol_alignment.ipynb
├── src/              # Cleaning, estimation, and plotting modules by analysis
│   ├── _01_race_and_use_of_force/
│   ├── _02_crime_decrease/
│   ├── _03_stop_search_disparities/
│   ├── _04_weekly_calls_and_stops/
│   ├── _05_welfare_check_disparities/
│   └── _06_police_patrol_alignment/
├── tests/            # Six unittest modules, one per analysis
├── tables/           # Generated result tables (CSV)
├── figures/          # Generated figures (PNG)
├── Makefile          # Environment setup, tests, notebook execution, and site build
├── environment.yml   # Conda environment and dependencies
├── myst.yml          # MyST site configuration and navigation
├── ai-documentation.txt
├── instructions.md   # Course project specification
├── .gitignore        # Files excluded from version control
└── LICENSE           # MIT license
```

## Setup

To work in a browser, open the Binder badge at the top of this page. If JupyterLab prompts for a kernel, select the Python 3 kernel available in Binder.

To run the project locally, use a shell with Git, Conda, and `make` available. Clone the repository, then run `make env` from its root.

```sh
git clone https://github.com/UCB-stat159-f26/final-project-3-team-13.git
cd final-project-3-team-13
make env
```

`make env` creates or updates the `finalproject-team13` Conda environment and registers the Jupyter kernel used by the Makefile.

## Running the analysis

From the repository root, run the test suite and all notebooks with `make all`. The analyses write results to `tables/` and `figures/` and save notebook outputs in place. To rerun one analysis, use its target, for example `make analysis-03`. To work interactively, activate the environment and run JupyterLab.

```sh
conda activate finalproject-team13
jupyter lab
```

## Testing

Run just the unit tests from the repository root with `make test`.

## Building and previewing the website

After `make env`, run `make site` from the repository root. It runs the tests and notebooks, then renders the static MyST site into `_build/html/`. Use `make clean` first to clear a previous site build.

```sh
make site
conda run --no-capture-output -n finalproject-team13 myst start
```

Open the local URL printed by MyST to preview the report. When you only need to render the saved outputs, run `conda run -n finalproject-team13 myst build --html`. The Main Report uses saved figures and prose, so review its written findings after any changes to the analysis results.

## Publishing to GitHub Pages

Run `make site`, review the changes, and commit the updated notebooks, figures, tables, and any source edits. Push your branch and merge it into `main`. The **Publish MyST site** workflow runs on pushes to `main` and builds the site from the committed outputs. GitHub Pages uses **GitHub Actions** as its source under **Settings → Pages**.

After the workflow succeeds for your commit, open the live site and check the Main Report, its figures, and the analysis pages. You can also manually run **Publish MyST site** on `main` from the Actions tab to redeploy the current commit. [GitHub Actions runs](https://github.com/UCB-stat159-f26/final-project-3-team-13/actions/workflows/deploy.yml) · [Live MyST report](https://ucb-stat159-f26.github.io/final-project-3-team-13/)

## Team

Jackie Dai, Jennifer Huang, and Diego Vanegas. The overview lists the analyst for each research question.

## License

The project code is available under the [MIT License](https://github.com/UCB-stat159-f26/final-project-3-team-13/blob/main/LICENSE).