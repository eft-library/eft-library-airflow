"""Clean historical records in the Airflow metadata database."""

from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator
from custom_module.dag_failure_alert import add_failure_watcher, send_dag_failure_email


with DAG(
    dag_id="dags_airflow_db_clean",
    schedule="5 4 1 * *",
    start_date=pendulum.datetime(2026, 11, 30, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    on_failure_callback=send_dag_failure_email,
    tags=["airflow", "maintenance"],
) as dag:
    clean_metadata = BashOperator(
        task_id="clean_metadata",
        bash_command=r"""
            cutoff='{{ (dag_run.start_date - macros.timedelta(days=30)).isoformat() }}'
            tables='dag_run,task_instance,task_instance_history,xcom,job,log'
            printf '[db clean] mode=dry-run retention_days=30 cutoff=%s\n' "$cutoff"
            printf '[db clean] tables=%s\n' "$tables"

            exec airflow db clean \
                --clean-before-timestamp "$cutoff" \
                --tables "$tables" \
                --batch-size 1000 \
                --dry-run
        """,
        execution_timeout=timedelta(minutes=45),
        skip_on_exit_code=None,
        do_xcom_push=False,
        retries=0,
    )

add_failure_watcher(dag)
