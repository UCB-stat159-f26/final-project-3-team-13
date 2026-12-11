# Behind Berkeley’s Policing Numbers

*STAT 159 Final Project · Fall 2026 · Team 13*

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/UCB-stat159-f26/final-project-3-team-13/main)

[Read the main report](notebooks/Main_Report.ipynb) · [Author contributions and reflections](notebooks/Author_Contributions_and_Reflections.ipynb)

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

1. **Use of force.** Level 1 was the most common force level for eight of the ten most frequently recorded reasons. When officers gave “Reported as Armed” as the reason, 82.1% of uses were classified as Level 2. [Force levels by reason](tables/01_force_levels_by_reason.csv)
2. **Reported crime.** Berkeley recorded 4,509 cases in the first half of 2026, down 2.9% from 4,646 in the same months of 2025. Over that period, misdemeanor theft under $950 rose from 899 to 991 cases. [Monthly counts](tables/02_crime_monthly_comparison.csv) · [Changes by offense](tables/02_crime_incident_type_changes.csv)
3. **Traffic-stop searches.** Among people stopped in vehicles, officers documented a person search for 4.89% of those perceived as Black/African American, 2.02% of those perceived as Hispanic/Latine(x), and 1.65% of those perceived as White. [Search counts and rates](tables/03_stop_search_rates.csv)
4. **Weekly calls and stops.** Across 123 weeks, most call types showed little association with call-related stop counts. For 95 of 104 call types, the Spearman correlation was between −0.20 and +0.20. [Weekly correlations by call type](tables/04_weekly_911_call_type_stop_correlations.csv)
5. **Welfare checks.** A psychiatric hold was recorded in 66.5% of welfare-check records with a disability label and 21.7% of records with the field blank. A blank field leaves disability status unknown. [Welfare-check outcomes](tables/05_disability_outcomes.csv)
6. **Geographic alignment.** Across nine Berkeley ZIP codes, areas with more community calls generally had more officer-initiated incidents (Spearman correlation 0.983). ZIP 94703 accounted for 1.50 times as large a share of officer-initiated incidents as of community calls. [Activity by ZIP code](tables/06_major_zip_activity.csv)

## Data

The four CSV exports used by the notebooks are included in the repository. Each analysis notebook documents its date range and which records it includes. [Berkeley Police Transparency Hub](https://bpd-transparency-initiative-berkeleypd.hub.arcgis.com/search)

| Dataset | Local file |
| --- | --- |
| Use of force | [use_of_force.csv](data/use_of_force.csv) |
| Reported crime | [crime.csv](data/crime.csv) |
| Police stops | [stop_data.csv](data/stop_data.csv) |
| Calls for service | [calls_for_service.csv](data/calls_for_service.csv) |

## Repository structure

```text
final-project-3-team-13/
├── README.md
├── notebooks/
│   ├── Main_Report.ipynb                            # Findings from all six analyses
│   ├── Author_Contributions_and_Reflections.ipynb   # Team reflections placeholder
│   ├── 01_race_and_use_of_force.ipynb
│   ├── 02_crime_decrease.ipynb
│   ├── 03_stop_search_disparities.ipynb
│   ├── 04_weekly_calls_and_stops.ipynb
│   ├── 05_welfare_check_disparities.ipynb
│   └── 06_police_patrol_alignment.ipynb
├── data/             # Four source CSVs
├── src/              # Cleaning, estimation, and plotting functions for each analysis
├── tests/            # One Python unit test module per analysis
├── tables/           # Result tables in CSV format, numbered by analysis
├── figures/          # Plots in PNG format, numbered by analysis
├── environment.yml   # Conda environment and Python dependencies
├── instructions.md   # Course project specification
├── .gitignore        # Files excluded from version control
└── LICENSE           # MIT license
```

## Setup

To work in a browser, open the Binder badge at the top of this page. To run the project locally, clone the repository and create the Conda environment.

```sh
git clone https://github.com/UCB-stat159-f26/final-project-3-team-13.git
cd final-project-3-team-13
conda env create -f environment.yml
conda activate finalproject-team13
```

If you already have the environment, update it with `conda env update -f environment.yml`.

## Running the analysis

From the repository root with the environment active, run `jupyter lab`. Open any numbered analysis notebook and choose **Run → Run All Cells** to regenerate its tables and figures.

To execute all six analyses in one command and save the executed notebooks in place, run:

```sh
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=python3 "notebooks/0*.ipynb"
```

## Testing

Run the Python unit tests from the repository root with the Conda environment active.

```sh
python -m unittest discover -s tests
```

## Team

Jackie Dai, Jennifer Huang, and Diego Vanegas. The overview lists the analyst for each research question.

## License

This project uses the [MIT License](LICENSE).
