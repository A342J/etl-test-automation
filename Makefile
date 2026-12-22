.PHONY: source etl test test-defects
source:        ## generate the source extract
	python etl/generate_source.py
etl:           ## run the ETL into warehouse/warehouse.duckdb
	python etl/etl_job.py
test:          ## full test suite against the correct ETL (all should pass)
	pytest -v
test-defects:  ## same suite against the ETL with injected bugs (failures expected)
	ETL_DEFECTS=1 pytest -v || true
