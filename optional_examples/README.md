# Optional examples — NOT executed

> **These files are illustrative sketches only. They are not run by the
> pipeline, the tests, or CI, and no claim is made that they were executed
> against dbt, Airflow, Kafka, or PySpark.** The runnable core is Python
> stdlib + SQLite. These show how the same medallion design would map onto
> common production tools.

- `dbt_supplier_risk.sql` — dbt-style model sketch for the gold risk mart.
- `airflow_dag.py` — Airflow DAG sketch wiring the same stages.
- `kafka_signal_consumer.py` — streaming disruption-signal consumer sketch.
- `pyspark_silver.py` — PySpark bronze→silver sketch for larger volumes.
