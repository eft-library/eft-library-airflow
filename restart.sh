#!/bin/sh

if [ "$#" -ne 1 ] || [ "$1" != "restart" ]; then
    echo "사용법 sh $0 restart" >&2
    exit 2
fi

cd /home/airflow || exit 1
exec docker compose restart airflow-scheduler
