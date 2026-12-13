"""Collect regular-mode achievements and email changes to the source ID set."""

from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.providers.smtp.operators.smtp import EmailOperator
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.providers.standard.operators.python import BranchPythonOperator, PythonOperator
from custom_module.achievement import collect_achievements
from custom_module.dag_failure_alert import add_failure_watcher, send_dag_failure_email


def choose_email_branch(ti):
    result = ti.xcom_pull(task_ids="collect_achievements")
    return "send_change_email" if result["html_content"] else "no_achievement_changes"


with DAG(
    dag_id="dags_achievement",
    schedule="23 0 * * *",
    start_date=pendulum.datetime(2026, 12, 14, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    default_args={"owner": "airflow", "retries": 1, "retry_delay": timedelta(minutes=5)},
    on_failure_callback=send_dag_failure_email,
    tags=["achievement", "postgresql", "tarkov-dev-api"],
) as dag:
    collect = PythonOperator(
        task_id="collect_achievements",
        python_callable=collect_achievements,
        op_kwargs={"postgres_conn_id": "platform_db"},
        show_return_value_in_logs=False,
    )
    branch = BranchPythonOperator(
        task_id="choose_email_branch",
        python_callable=choose_email_branch,
    )
    email = EmailOperator(
        task_id="send_change_email",
        to=["poeynus@gmail.com", "moonjipsa@gmail.com"],
        subject="[EFT Library] Achievement API 데이터 변경 감지",
        html_content="{{ ti.xcom_pull(task_ids='collect_achievements')['html_content'] }}",
        conn_id="smtp_gmail",
        from_email="poeynus@gmail.com",
    )
    unchanged = EmptyOperator(task_id="no_achievement_changes")
    collect >> branch >> [email, unchanged]

add_failure_watcher(dag)
