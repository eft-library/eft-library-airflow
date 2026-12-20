from airflow import DAG
from custom_module.dag_failure_alert import add_failure_watcher, send_dag_failure_email
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator
from airflow.providers.amazon.aws.transfers.local_to_s3 import LocalFilesystemToS3Operator
import datetime
import pendulum
from custom_module.data_dump_func import dump_script, remove_old_file_script, remove_old_rustfs_backups


today = "{{ dag_run.start_date.astimezone(dag.timezone).strftime('%Y_%m_%d') }}"
backup_filename = f"{today}_backup.dump"
backup_file_path = f"/opt/airflow/latest_data/{backup_filename}"

with DAG(
    on_failure_callback=send_dag_failure_email,
    dag_id="dags_data_dump",
    schedule="0 0 * * *",
    start_date=pendulum.datetime(2021, 1, 1, tz="Asia/Seoul"),
    catchup=False,
    max_active_runs=1,
    dagrun_timeout=datetime.timedelta(minutes=60),
    tags=["postgresql", "data_dump"],
) as dag:

    data_dump_task = BashOperator(
        task_id="data_dump",
        bash_command=dump_script(backup_file_path),
        skip_on_exit_code=None,
    )

    upload_to_rustfs = LocalFilesystemToS3Operator(
        task_id="upload_to_rustfs",
        filename=backup_file_path,
        dest_key=backup_filename,
        dest_bucket="postgresql",
        aws_conn_id="rustfs_storage",
        replace=True,
        retries=2,
        retry_delay=datetime.timedelta(minutes=1),
    )

    success_task = BashOperator(
        task_id="success_task",
        bash_command=remove_old_file_script(),
    )

    cleanup_rustfs = PythonOperator(
        task_id="cleanup_rustfs",
        python_callable=remove_old_rustfs_backups,
        retries=2,
        retry_delay=datetime.timedelta(minutes=1),
        do_xcom_push=False,
    )

    data_dump_task >> upload_to_rustfs >> success_task
    upload_to_rustfs >> cleanup_rustfs

add_failure_watcher(dag)
