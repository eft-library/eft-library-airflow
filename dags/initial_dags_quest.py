import os
import pendulum

from airflow import DAG
from custom_module.dag_failure_alert import add_failure_watcher, send_dag_failure_email
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import get_current_context
from airflow.task.trigger_rule import TriggerRule

from custom_module.quest_task_func import fetch_quest_files, load_quest_files


default_args = {
    "owner": "airflow",
    "retries": 1,
    "retry_delay": pendulum.duration(minutes=5),
}

en_path = "/opt/airflow/tmp/v3_initial_quest_en_list.json"
ko_path = "/opt/airflow/tmp/v3_initial_quest_ko_list.json"
ja_path = "/opt/airflow/tmp/v3_initial_quest_ja_list.json"


with DAG(
    on_failure_callback=send_dag_failure_email,
    dag_id="initial_dags_quest",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 3, 1, tz="Asia/Seoul"),
    schedule=None,
    tags=["postgresql", "tarkov-dev-api", "initial-load", "manual-only"],
    catchup=False,
    max_active_runs=1,
) as dag:

    def fetch_quest():
        return fetch_quest_files({"en": en_path, "ko": ko_path, "ja": ja_path})

    def upsert_quest(postgres_conn_id):
        paths = get_current_context()["ti"].xcom_pull(task_ids="fetch_quest")
        load_quest_files(paths, postgres_conn_id)

    def remove_json_files():
        files = [en_path, ko_path, ja_path]

        for path in files:
            try:
                if os.path.exists(path):
                    os.remove(path)
                    print(f"Deleted: {path}")
                else:
                    print(f"File not found: {path}")
            except Exception as e:
                print(f"Error deleting {path}: {e}")

    fetch_quest_task = PythonOperator(
        task_id="fetch_quest",
        python_callable=fetch_quest,
    )

    upsert_quest_task = PythonOperator(
        task_id="upsert_quest",
        python_callable=upsert_quest,
        op_kwargs={"postgres_conn_id": "platform_db"},
    )

    remove_json_files_task = PythonOperator(
        task_id="remove_json_files",
        python_callable=remove_json_files,
        trigger_rule=TriggerRule.ALL_DONE,
    )

    fetch_quest_task >> upsert_quest_task >> remove_json_files_task

add_failure_watcher(dag)
