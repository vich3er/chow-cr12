-- СР 12. Зіркова схема: аналіз фідбеків пацієнтів (SQLite; сумісне з PostgreSQL з точністю до типів)
-- ЗЕРНО: один рядок = одне згадування одного концепту (аспекту) в одному відгуку пацієнта.

PRAGMA foreign_keys = ON;

CREATE TABLE dim_date (
    date_key      INTEGER PRIMARY KEY,          -- YYYYMMDD
    full_date     DATE    NOT NULL UNIQUE,
    day_of_month  INTEGER NOT NULL,
    iso_week      INTEGER NOT NULL,
    month_num     INTEGER NOT NULL,
    month_name    TEXT    NOT NULL,
    year_month    TEXT    NOT NULL,             -- 2026-03
    quarter_num   INTEGER NOT NULL,
    year_num      INTEGER NOT NULL,
    is_weekend    INTEGER NOT NULL CHECK (is_weekend IN (0,1))
);  -- ієрархія: день -> тиждень/місяць -> квартал -> рік

CREATE TABLE dim_department (
    department_key  INTEGER PRIMARY KEY,
    department_code TEXT NOT NULL UNIQUE,
    department_name TEXT NOT NULL,
    facility_name   TEXT NOT NULL               -- ієрархія: відділення -> корпус
);

CREATE TABLE dim_channel (
    channel_key  INTEGER PRIMARY KEY,
    channel_name TEXT NOT NULL UNIQUE,          -- анкета, застосунок, кол-центр, кіоск, e-mail
    is_digital   INTEGER NOT NULL CHECK (is_digital IN (0,1))
);

-- Вузли семантичної мережі (SCD тип 1: перезаписуємо назви/категорії)
CREATE TABLE dim_concept (
    concept_key        INTEGER PRIMARY KEY,
    concept_name       TEXT NOT NULL UNIQUE,    -- напр. «Час очікування»
    parent_concept_key INTEGER REFERENCES dim_concept(concept_key), -- зв'язок is_a
    category_name      TEXT NOT NULL,           -- ієрархія: концепт -> категорія аспекту -> домен
    domain_name        TEXT NOT NULL            -- «Клінічний» / «Сервісний» / «Організаційний»
);

-- Пацієнт: SCD тип 2 (змінюються група ризику й діагностична група)
CREATE TABLE dim_patient (
    patient_key     INTEGER PRIMARY KEY,        -- сурогатний ключ
    patient_pseudo  TEXT NOT NULL,              -- хеш бізнес-ключа (без ПІБ)
    age_group       TEXT NOT NULL,
    gender          TEXT NOT NULL,
    diagnosis_group TEXT NOT NULL,
    risk_level      TEXT NOT NULL CHECK (risk_level IN ('низький','середній','високий')),
    valid_from      DATE NOT NULL,
    valid_to        DATE NOT NULL,              -- 9999-12-31 для поточного запису
    is_current      INTEGER NOT NULL CHECK (is_current IN (0,1))
);
CREATE INDEX ix_patient_pseudo ON dim_patient(patient_pseudo, valid_from);

-- Таблиця фактів
CREATE TABLE fact_feedback_mention (
    date_key        INTEGER NOT NULL REFERENCES dim_date(date_key),
    patient_key     INTEGER NOT NULL REFERENCES dim_patient(patient_key),
    department_key  INTEGER NOT NULL REFERENCES dim_department(department_key),
    channel_key     INTEGER NOT NULL REFERENCES dim_channel(channel_key),
    concept_key     INTEGER NOT NULL REFERENCES dim_concept(concept_key),
    feedback_id     TEXT    NOT NULL,           -- вироджений вимір (номер відгуку)
    mention_cnt     INTEGER NOT NULL DEFAULT 1 CHECK (mention_cnt = 1), -- АДИТИВНА
    is_negative     INTEGER NOT NULL CHECK (is_negative IN (0,1)),      -- АДИТИВНА
    sentiment_score REAL    NOT NULL CHECK (sentiment_score BETWEEN -1 AND 1), -- НЕАДИТИВНА (лише AVG)
    response_hours  REAL,                       -- НЕАДИТИВНА (лише AVG), NULL = без відповіді
    PRIMARY KEY (feedback_id, concept_key)
);
CREATE INDEX ix_fact_date    ON fact_feedback_mention(date_key);
CREATE INDEX ix_fact_dept    ON fact_feedback_mention(department_key);
CREATE INDEX ix_fact_concept ON fact_feedback_mention(concept_key);

-- Семантична мережа: ребра між концептами (outrigger; поза зіркою)
CREATE TABLE concept_relation (
    subject_concept_key INTEGER NOT NULL REFERENCES dim_concept(concept_key),
    predicate           TEXT    NOT NULL CHECK (predicate IN ('is_a','part_of','causes','related_to')),
    object_concept_key  INTEGER NOT NULL REFERENCES dim_concept(concept_key),
    weight              REAL    NOT NULL DEFAULT 1.0,
    PRIMARY KEY (subject_concept_key, predicate, object_concept_key)
);
