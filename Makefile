.PHONY: pipeline clean db parquet export test

pipeline:
	python -m src.pipeline --force

clean:
	python -m src.pipeline --step clean

db:
	python -m src.pipeline --step db

parquet:
	python -m src.pipeline --step parquet

export:
	python -m src.pipeline --step export --force

test:
	python -m pytest -q
