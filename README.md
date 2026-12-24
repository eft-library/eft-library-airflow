# 타르코프 도서관 · Airflow

[타르코프 도서관](https://eftlibrary.com)에서 사용하는 게임 데이터를 주기적으로 갱신하는 프로젝트입니다.

아이템 가격, 퀘스트, 지도, 보스 정보는 게임 업데이트에 따라 달라집니다. 이 저장소는 외부 API에서 데이터를 가져와 서비스에 맞게 정리하고, 데이터베이스에 저장하는 일을 맡습니다. 화면에서 사용할 JSON 파일을 만들고, DB를 백업하며, 서비스 상태를 확인하는 작업도 함께 관리합니다.

작업을 정해진 시간에 실행하고 실행 결과를 확인하기 위해 **Apache Airflow**를 사용합니다.

## 전체 서비스에서 맡은 역할

아래 그림은 타르코프 도서관의 전체 구성입니다. 이 저장소는 그중 데이터 수집과 정기 작업을 담당하는 Airflow에 해당합니다.

<img width="1344" height="1178" alt="261029_detail_arch" src="https://github.com/user-attachments/assets/b995e80f-8827-49a1-9d35-13d3db581014" />

주요 데이터 출처는 Tarkov Dev의 JSON API(`https://json.tarkov.dev`)입니다. 수집한 데이터를 바탕으로 서비스에서 필요한 설명이나 번역을 보완합니다.

## 데이터가 화면에 전달되기까지

크게 두 단계로 나누어 볼 수 있습니다.

```mermaid
flowchart LR
    A[Tarkov Dev JSON API] --> B[데이터 수집·정리]
    B --> C[(PostgreSQL)]
    C --> D[백엔드 API 또는 DB 조회]
    D --> E[화면용 JSON 생성]
    E --> F[웹사이트에서 사용]
```

## 정의 되어 있는 작업들

| 작업                 | 담당 파일                                                       | 하는 일                                              |
| -------------------- | --------------------------------------------------------------- | ---------------------------------------------------- |
| 게임 정보 갱신       | `dags_item.py`, `dags_quest.py`, `dags_map.py` 등      | 아이템·퀘스트·지도·보스·은신처·상인 정보 갱신        |
| 업적 정보 갱신       | `dags_achievement.py`                                           | 매일 00:23 KST 업적 저장 및 원천 ID 변경 알림         |
| 아이템 가격 갱신     | `dags_item_price.py`                                         | PVP·PVE·시즌 가격 저장 및 오래된 일반 가격 이력 정리 |
| 지도 위치 정보 갱신  | `dags_live_map_point.py`, `dags_live_map_static_point.py` | 퀘스트 관련 위치와 고정 지점 정보 갱신               |
| 검색 자동완성 갱신   | `dags_autocomplete.py`                                       | 검색에 사용하는 자동완성 데이터 갱신                 |
| 화면용 JSON 생성     | `dags_*_static_json.py`                                      | 실시간 지도·시세·상인·총기 모딩 JSON 생성              |
| DB 백업              | `dags_data_dump.py`                                             | 선택한 테이블을 압축된 PostgreSQL 아카이브로 백업             |
| 서비스 상태 확인     | `dags_health_check.py`                                          | 서비스 상태와 응답 시간을 확인하고 기록              |

각 파일은 [dags](dags) 폴더에서 확인할 수 있습니다. `initial_dags_*.py`는 초기 적재용이며 자동 실행 일정 없이 수동으로 실행합니다. 정기 갱신용 DAG와 구분해서 사용합니다.

## 실행 환경과 설정

운영 환경은 **Python 3.13, Airflow 3.1.5, PostgreSQL**을 사용합니다.

이 저장소는 운영 중인 Airflow에 DAG와 공통 모듈을 배치하는 구조입니다. 로컬에서 실행하려면 Airflow와 관련 provider 패키지, DB 연결, 파일 저장 경로를 별도로 준비해야 합니다.

DB, 메일, 객체 저장소 연결 및 작업용 경로를 배포 환경에서 별도로 관리합니다. 실행 계정의 PostgreSQL 인증과 저장 경로 쓰기 권한을 확인합니다.

[개발 기록 · Velog](https://velog.io/@poeynus/series/Airflow-%EA%B0%9C%EB%B0%9C)
