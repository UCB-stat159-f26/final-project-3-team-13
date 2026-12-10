CONDA ?= conda
ENV_NAME ?= finalproject-team13
REQ_FILE = environment.yml
RUN = $(CONDA) run --no-capture-output -n $(ENV_NAME)
MYST = $(RUN) myst

# the analysis rules below list which raw CSVs each notebook needs
FORCE_DATA = data/use_of_force.csv
CRIME_DATA = data/crime.csv
STOP_DATA = data/stop_data.csv
CALLS_DATA = data/calls_for_service.csv

FORCE_NOTEBOOK = notebooks/01_race_and_use_of_force.ipynb
CRIME_NOTEBOOK = notebooks/02_crime_decrease.ipynb
SEARCH_NOTEBOOK = notebooks/03_stop_search_disparities.ipynb
CALLS_NOTEBOOK = notebooks/04_weekly_calls_and_stops.ipynb
WELFARE_NOTEBOOK = notebooks/05_welfare_check_disparities.ipynb
PATROL_NOTEBOOK = notebooks/06_police_patrol_alignment.ipynb
MAIN_NOTEBOOK = notebooks/Main_Report.ipynb
CONTRIBUTIONS_NOTEBOOK = notebooks/Author_Contributions_and_Reflections.ipynb

# use the team kernel for every notebook and save its outputs in place
EXECUTE = $(RUN) jupyter nbconvert --to notebook --execute --inplace \
	--ExecutePreprocessor.kernel_name="$(ENV_NAME)" \
	--ExecutePreprocessor.timeout=600

.PHONY: all env test notebooks figures report contributions site clean
.PHONY: analysis-01 analysis-02 analysis-03 analysis-04 analysis-05 analysis-06

# run the tests and all notebooks for the reproducibility check
all: test notebooks

# create the environment on first setup and update it when it already exists
# register the kernel name used by the notebook execution command above
env: $(REQ_FILE)
	@if $(CONDA) env list | awk -v name="$(ENV_NAME)" '$$1 == name { found = 1 } END { exit !found }'; then \
		$(CONDA) env update -n "$(ENV_NAME)" -f "$<"; \
	else \
		$(CONDA) env create -n "$(ENV_NAME)" -f "$<"; \
	fi
	$(RUN) python -m ipykernel install --sys-prefix --name "$(ENV_NAME)"

test: $(REQ_FILE)
	$(RUN) python -m unittest discover -s tests -v

notebooks: report contributions

# each analysis notebook writes its own figures and summary tables
figures: analysis-01 analysis-02 analysis-03 analysis-04 analysis-05 analysis-06

analysis-01: $(FORCE_NOTEBOOK) $(FORCE_DATA) $(REQ_FILE)
	$(EXECUTE) "$<"

analysis-02: $(CRIME_NOTEBOOK) $(CRIME_DATA) $(REQ_FILE)
	$(EXECUTE) "$<"

analysis-03: $(SEARCH_NOTEBOOK) $(STOP_DATA) $(REQ_FILE)
	$(EXECUTE) "$<"

analysis-04: $(CALLS_NOTEBOOK) $(CALLS_DATA) $(STOP_DATA) $(REQ_FILE)
	$(EXECUTE) "$<"

analysis-05: $(WELFARE_NOTEBOOK) $(STOP_DATA) $(REQ_FILE)
	$(EXECUTE) "$<"

analysis-06: $(PATROL_NOTEBOOK) $(CALLS_DATA) $(CRIME_DATA) $(REQ_FILE)
	$(EXECUTE) "$<"

# the main report reads outputs from the analysis notebooks
report: $(MAIN_NOTEBOOK) figures $(REQ_FILE)
	$(EXECUTE) "$<"

contributions: $(CONTRIBUTIONS_NOTEBOOK) $(REQ_FILE)
	$(EXECUTE) "$<"

# build the website after the notebooks have refreshed their outputs
site: myst.yml all
	$(MYST) build --html

# clear the generated MyST build so the site can be rendered fresh
clean:
	rm -rf _build
