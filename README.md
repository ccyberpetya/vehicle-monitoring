# Система мониторинга парка транспортных средств

## 1. Назначение проекта

Проект представляет собой стенд для сбора, хранения, обработки и
визуализации телеметрии транспортных средств, а также метрик серверной
инфраструктуры и PostgreSQL.

Телеметрия транспортных средств передаётся в формате JSON через MQTT.
MQTT-экспортер принимает сообщения, преобразует их в метрики Prometheus
и предоставляет HTTP-эндпоинт `/metrics`.

Prometheus собирает и хранит метрики, Grafana используется для их
визуализации, а Alertmanager принимает сработавшие алерты.

---

## 2. Архитектура системы

Основной поток телеметрии:

```text
MQTT Generator
      ↓
Eclipse Mosquitto
      ↓
MQTT Exporter
      ↓
Prometheus
      ↓
Grafana
```

Дополнительные источники метрик:

```text
Node Exporter → Prometheus
PostgreSQL → Postgres Exporter → Prometheus
Prometheus → Alertmanager
```

Полная схема:

```text
┌──────────────────┐
│ MQTT Generator   │
└────────┬─────────┘
         │ JSON / MQTT
         ▼
┌──────────────────┐
│ Eclipse Mosquitto│
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ MQTT Exporter    │
│ /metrics :8000   │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Prometheus       │
│ :9090            │
└──────┬─────┬─────┘
       │     │
       │     └──────────────► Alertmanager :9093
       │
       ▼
┌──────────────────┐
│ Grafana          │
│ :3000            │
└──────────────────┘

Node Exporter :9100 ─────────► Prometheus
Postgres Exporter :9187 ─────► Prometheus
PostgreSQL :5432
```

---

## 3. Состав стенда

В проект входят следующие компоненты:

- Eclipse Mosquitto — MQTT-брокер;
- MQTT Generator — генератор тестовой телеметрии;
- MQTT Exporter — преобразование MQTT JSON в Prometheus-метрики;
- Prometheus — сбор и хранение метрик;
- Grafana — визуализация метрик;
- Node Exporter — сбор метрик Linux-сервера;
- PostgreSQL — тестовая база данных;
- Postgres Exporter — сбор метрик PostgreSQL;
- Alertmanager — обработка сработавших алертов.

---

## 4. Требования

Для запуска стенда необходимы:

- Linux;
- Docker;
- Docker Compose;
- не менее 2 ГБ оперативной памяти;
- свободное место на диске;
- доступные порты:
  - `1883`;
  - `3000`;
  - `5432`;
  - `8000`;
  - `9090`;
  - `9093`;
  - `9100`;
  - `9187`.

---

## 5. Структура проекта

```text
vehicle-monitoring/
├── docker-compose.yml
├── README.md
├── .gitignore
├── .env.example
│
├── alertmanager/
│   └── alertmanager.yml
│
├── grafana/
│   └── dashboards/
│       ├── fleet-status.json
│       ├── robot-details.json
│       └── server-infrastructure.json
│
├── mosquitto/
│   └── config/
│       └── mosquitto.conf
│
├── mqtt-exporter/
│   ├── Dockerfile
│   ├── exporter.py
│   └── requirements.txt
│
├── mqtt-generator/
│   ├── Dockerfile
│   ├── generator.py
│   └── requirements.txt
│
├── prometheus/
│   ├── prometheus.yml
│   └── rules/
│       └── vehicle-alerts.yml
│
└── screenshots/
```

---

## 6. Запуск стенда

Перейти в каталог проекта:

```bash
cd /home/k8s/vehicle-monitoring
```

Собрать и запустить контейнеры:

```bash
docker compose up -d --build
```

Проверить состояние:

```bash
docker compose ps
```

Все сервисы должны находиться в состоянии `Up`.

---

## 7. Остановка стенда

Остановить контейнеры:

```bash
docker compose stop
```

Запустить повторно:

```bash
docker compose start
```

Остановить и удалить контейнеры:

```bash
docker compose down
```

Docker volumes при обычном `docker compose down` сохраняются.

Для удаления volumes используется:

```bash
docker compose down -v
```

Эта команда удаляет сохранённые данные Grafana, Prometheus и PostgreSQL,
поэтому применять её следует только при полном удалении стенда.

---

## 8. Автоматический запуск после перезагрузки

Для всех контейнеров настроена политика:

```yaml
restart: unless-stopped
```

Docker также включён в автозапуск:

```bash
systemctl is-enabled docker
```

Ожидаемый результат:

```text
enabled
```

Благодаря этому контейнеры автоматически запускаются после перезагрузки
виртуальной машины.

---

## 9. Адреса сервисов

После запуска доступны следующие интерфейсы:

- Grafana:

```text
http://SERVER_IP:3000
```

- Prometheus:

```text
http://SERVER_IP:9090
```

- Alertmanager:

```text
http://SERVER_IP:9093
```

- MQTT Exporter:

```text
http://SERVER_IP:8000/metrics
```

- Node Exporter:

```text
http://SERVER_IP:9100/metrics
```

- Postgres Exporter:

```text
http://SERVER_IP:9187/metrics
```

- MQTT Broker:

```text
SERVER_IP:1883
```

- PostgreSQL:

```text
SERVER_IP:5432
```

---

## 10. MQTT-топики

Формат MQTT-топика:

```text
<vehicle_type>/<fuel_type>/<vehicle_id>/telemetry
```

Примеры:

```text
tractor/diesel/1/telemetry
tractor/diesel/2/telemetry
robot/electric/12/telemetry
```

Поддерживаемые значения `vehicle_type`:

```text
tractor
forklift
cart
robot
```

Поддерживаемые значения `fuel_type`:

```text
diesel
electric
```

---

## 11. Формат MQTT-сообщения

Пример сообщения:

```json
{
  "schema_version": 1,
  "vehicle_id": "1",
  "vehicle_type": "tractor",
  "fuel_type": "diesel",
  "timestamp": 1700000000000,
  "metrics": {
    "gps_lat": 55.7558,
    "gps_lon": 37.6173,
    "gps_alt": 17.8,
    "speed_kmh": 14.2,
    "engine_status": "on",
    "engine_rpm": 1200,
    "fuel_level_pct": 78,
    "temp_c": 82.5,
    "oil_pressure_bar": 2.1,
    "engine_hours": 1234.5
  },
  "events": []
}
```

---

## 12. Тестовые транспортные средства

В генераторе настроены три тестовых транспортных средства:

| ID | Тип техники | Тип питания |
|---:|---|---|
| 1 | tractor | diesel |
| 2 | tractor | diesel |
| 12 | robot | electric |

Генератор публикует телеметрию каждые несколько секунд.

Проверка логов:

```bash
docker compose logs -f mqtt-generator
```

Пример:

```text
Published telemetry to tractor/diesel/1/telemetry
Published telemetry to tractor/diesel/2/telemetry
Published telemetry to robot/electric/12/telemetry
```

---

## 13. MQTT Exporter

MQTT Exporter:

- подключается к Eclipse Mosquitto;
- подписывается на топики:

```text
+/+/+/telemetry
```

- принимает JSON-сообщения;
- извлекает числовые и строковые значения;
- преобразует данные в Prometheus-метрики;
- предоставляет эндпоинт:

```text
http://mqtt-exporter:8000/metrics
```

Проверка:

```bash
curl -s http://localhost:8000/metrics | grep '^vehicle_'
```

---

## 14. Метрики транспортных средств

### 14.1. Общие метрики

```text
vehicle_last_seen_timestamp_seconds
vehicle_gps_latitude
vehicle_gps_longitude
vehicle_gps_altitude_meters
vehicle_speed_kmh
vehicle_engine_status
```

### 14.2. Метрики дизельной техники

```text
vehicle_engine_rpm
vehicle_fuel_level_percent
vehicle_engine_temperature_celsius
vehicle_oil_pressure_bar
vehicle_engine_hours_total
```

### 14.3. Метрики электрической техники

```text
vehicle_battery_soc_percent
vehicle_battery_temperature_celsius
vehicle_current_amperes
vehicle_voltage_volts
```

### 14.4. Метрики роботизированной техники

```text
vehicle_operation_mode
vehicle_mission_status
vehicle_mission_info
vehicle_emergency_stop_status
vehicle_rtk_status
vehicle_steering_angle_degrees
vehicle_cpu_temperature_celsius
vehicle_lte_rssi_dbm
```

### 14.5. Метрики событий

```text
vehicle_events_total
```

В labels события передаются:

```text
vehicle_id
vehicle_type
fuel_type
event_type
severity
code
```

Текстовое поле `description` не используется как label, чтобы избежать
создания большого количества уникальных временных рядов.

---

## 15. Настройка Prometheus

Prometheus собирает метрики со следующих targets:

```yaml
scrape_configs:
  - job_name: mqtt-exporter
    static_configs:
      - targets:
          - mqtt-exporter:8000

  - job_name: node-exporter
    static_configs:
      - targets:
          - node-exporter:9100

  - job_name: postgres-exporter
    static_configs:
      - targets:
          - postgres-exporter:9187
```

Проверить targets можно по адресу:

```text
http://SERVER_IP:9090/targets
```

Все targets должны иметь статус:

```text
UP
```

Проверка API:

```bash
curl -s http://localhost:9090/api/v1/targets | python3 -m json.tool
```

---

## 16. Дашборды Grafana

В системе настроены три дашборда Grafana.

### 16.1. Состояние парка

Дашборд предназначен для общего контроля всего парка транспортных
средств.

На дашборде отображаются:

- общее количество транспортных средств;
- количество ТС в состоянии Online;
- количество ТС в состоянии Offline;
- таблица текущего состояния парка;
- идентификатор ТС;
- тип техники;
- тип питания;
- текущая скорость;
- статус связи Online/Offline;
- уровень топлива дизельной техники;
- уровень заряда электрической техники.

Статус транспортного средства определяется по времени поступления
последнего сообщения телеметрии.

В таблице числовые значения статуса преобразуются в текстовые:

```text
1 → Online
0 → Offline
```

Основные метрики:

```promql
vehicle_last_seen_timestamp_seconds
vehicle_speed_kmh
vehicle_fuel_level_percent
vehicle_battery_soc_percent
```

Общее количество ТС:

```promql
count(vehicle_last_seen_timestamp_seconds)
```

Количество ТС Online:

```promql
count(
  time() - vehicle_last_seen_timestamp_seconds < 30
)
```

Количество ТС Offline:

```promql
count(
  time() - vehicle_last_seen_timestamp_seconds >= 30
) or vector(0)
```

Таблица состояния парка использует запросы:

```promql
vehicle_speed_kmh
```

```promql
time() - vehicle_last_seen_timestamp_seconds < bool 30
```

Результаты объединяются по label:

```text
vehicle_id
```

На дашборде используются следующие панели:

- `Всего ТС`;
- `TS Online`;
- `TS Offline`;
- `Текущее состояние парка`;
- `Уровень топлива тракторов`;
- `Заряд электрической техники`.

---

### 16.2. Детальный статус робота

Дашборд предназначен для детального просмотра телеметрии выбранного
транспортного средства.

Для выбора транспорта используется переменная Grafana:

```text
vehicle_id
```

Значения загружаются из Prometheus:

```promql
label_values(vehicle_speed_kmh, vehicle_id)
```

На дашборде отображаются:

- текущая скорость;
- уровень топлива;
- температура транспортного средства;
- уровень заряда аккумулятора;
- температура вычислителя;
- уровень сигнала LTE;
- статус RTK;
- режим работы роботизированного ТС.

Основные запросы:

Скорость:

```promql
vehicle_speed_kmh{vehicle_id="$vehicle_id"}
```

Уровень топлива:

```promql
vehicle_fuel_level_percent{vehicle_id="$vehicle_id"}
```

Уровень заряда аккумулятора:

```promql
vehicle_battery_soc_percent{vehicle_id="$vehicle_id"}
```

Температура вычислителя:

```promql
vehicle_cpu_temperature_celsius{vehicle_id="$vehicle_id"}
```

Уровень LTE:

```promql
vehicle_lte_rssi_dbm{vehicle_id="$vehicle_id"}
```

Статус RTK:

```promql
vehicle_rtk_status{vehicle_id="$vehicle_id"}
```

Режим работы:

```promql
vehicle_operation_mode{vehicle_id="$vehicle_id"}
```

Для RTK и режима работы используется визуализация:

```text
State timeline
```

На дашборде используются следующие панели:

- `vehicle speed khm`;
- `level fuel`;
- `temp vehicle`;
- `battery soc percent`;
- `cpu temp celsius`;
- `level LTE`;
- `RTK`.

---

### 16.3. Серверная инфраструктура

Дашборд предназначен для мониторинга сервера, на котором развёрнут
стенд, а также состояния PostgreSQL.

На дашборде отображаются:

- загрузка CPU;
- использование оперативной памяти;
- использование корневого дискового раздела;
- доступность сервера;
- доступность PostgreSQL;
- количество подключений к PostgreSQL;
- размер баз данных PostgreSQL.

Загрузка CPU:

```promql
100 - (
  avg by (instance) (
    rate(node_cpu_seconds_total{mode="idle"}[5m]) * 100
  )
)
```

Использование RAM:

```promql
(
  1 -
  (
    node_memory_MemAvailable_bytes
    /
    node_memory_MemTotal_bytes
  )
) * 100
```

Использование диска:

```promql
(
  1 -
  node_filesystem_avail_bytes{
    mountpoint="/",
    fstype!~"tmpfs|overlay|squashfs"
  }
  /
  node_filesystem_size_bytes{
    mountpoint="/",
    fstype!~"tmpfs|overlay|squashfs"
  }
) * 100
```

Состояние сервера:

```promql
up{job="node-exporter"}
```

Состояние PostgreSQL:

```promql
up{job="postgres-exporter"}
```

Количество подключений PostgreSQL:

```promql
sum(pg_stat_activity_count)
```

Размер баз данных:

```promql
pg_database_size_bytes{
  datname!~"template0|template1"
}
```

Для состояния сервера и PostgreSQL используются преобразования:

```text
1 → Online
0 → Offline
```

На дашборде используются панели:

- `CPU`;
- `RAM`;
- `Disk Panel`;
- `Status Server`;
- `Status PostgresSQL`;
- `Connection to PostgresSQL`;
- `Size PostgresSQL`.

---

## 17. Определение состояния Online и Offline

Для рабочего варианта ТС считается Online, если телеметрия поступала
в течение последних пяти минут.

Online:

```promql
time() - vehicle_last_seen_timestamp_seconds < 300
```

Offline:

```promql
time() - vehicle_last_seen_timestamp_seconds >= 300
```

Для быстрой демонстрации на дашборде используется тестовый порог
30 секунд.

Online:

```promql
time() - vehicle_last_seen_timestamp_seconds < 30
```

Offline:

```promql
time() - vehicle_last_seen_timestamp_seconds >= 30
```

---

## 18. Метрики серверной инфраструктуры

Node Exporter предоставляет метрики:

```text
node_cpu_seconds_total
node_memory_MemAvailable_bytes
node_memory_MemTotal_bytes
node_filesystem_avail_bytes
node_filesystem_size_bytes
```

Проверка:

```bash
curl -s http://localhost:9100/metrics | head
```

---

## 19. Метрики PostgreSQL

Postgres Exporter предоставляет метрики:

```text
pg_up
pg_stat_activity_count
pg_database_size_bytes
pg_settings_max_connections
```

Проверка состояния БД:

```promql
pg_up
```

Количество подключений:

```promql
sum(pg_stat_activity_count)
```

Размер баз данных:

```promql
pg_database_size_bytes{
  datname!~"template0|template1"
}
```

Проверка:

```bash
curl -s http://localhost:9187/metrics | grep '^pg_'
```

---

## 20. Алерты

В Prometheus настроены следующие правила.

### 20.1. Потеря связи с ТС

```yaml
- alert: VehicleOffline
  expr: time() - vehicle_last_seen_timestamp_seconds > 300
  for: 1m
```

Условие срабатывает, если телеметрия от ТС не поступает более пяти минут.

### 20.2. Высокая температура вычислителя

```yaml
- alert: VehicleCpuTemperatureHigh
  expr: vehicle_cpu_temperature_celsius > 75
  for: 1m
```

Условие срабатывает, если температура вычислителя выше 75 °C.

### 20.3. RTK недоступен

```yaml
- alert: VehicleRtkUnavailable
  expr: vehicle_rtk_status{status="none"} == 1
  for: 30s
```

Условие срабатывает, если RTK находится в состоянии `none` более
30 секунд.

Полный файл правил:

```text
prometheus/rules/vehicle-alerts.yml
```

Проверка правил:

```bash
docker compose run --rm \
  --entrypoint promtool \
  prometheus \
  check rules /etc/prometheus/rules/vehicle-alerts.yml
```

Ожидаемый результат:

```text
SUCCESS: 3 rules found
```

---

## 21. Alertmanager

Prometheus передаёт сработавшие алерты в Alertmanager.

Проверка подключения:

```bash
curl -s http://localhost:9090/api/v1/alertmanagers \
  | python3 -m json.tool
```

Ожидаемый активный адрес:

```text
http://alertmanager:9093/api/v2/alerts
```

Alertmanager доступен по адресу:

```text
http://SERVER_IP:9093
```

В текущей конфигурации используется внутренний receiver:

```yaml
receivers:
  - name: default
```

---

## 22. Ограничение доставки уведомлений

Внешняя отправка уведомлений в Telegram не настроена, поскольку
Telegram API недоступен из сети стенда без прокси.

SMTP-отправка также не настроена, так как для неё требуется отдельный
почтовый аккаунт и пароль приложения.

Срабатывание правил проверено через:

- интерфейс Prometheus;
- интерфейс Alertmanager;
- изменение состояния правил `Inactive`, `Pending`, `Firing`.

Для полного подключения внешних уведомлений необходимо добавить
Telegram или Email receiver в конфигурацию Alertmanager.

