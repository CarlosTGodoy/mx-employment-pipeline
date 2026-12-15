# mx-employment-pipeline

ELT pipeline that extracts Mexican employment data from INEGI's API and models it in PostgreSQL for analysis.

## How it works

```
INEGI API ──extract──> data/raw/*.json ──load──> raw schema ──transform──> staging schema
```

| Step | Command | What it does |
|---|---|---|
| Extract | `python -m src.extract.inegi_client` | Downloads every indicator in `config/indicators.yml` and saves the API response as JSON in `data/raw/` |
| Load | `python -m src.load.to_postgres` | Loads the latest JSON per indicator into `raw.inegi_observations`, one row per observation |
| Transform | `python -m src.transform.run_sql` | Builds the `staging` layer (typed view and reference tables), then runs the data quality checks |

Every step can be re-run safely. Load and transform always rebuild from the latest download, so re-running them never duplicates data.

## Data

Quarterly data from INEGI's National Survey of Occupation and Employment (ENOE), from 2005 to the latest published quarter, for Mexico as a whole and for each of the 32 states.

| Indicator | Code |
|---|---|
| Economically active population | `economically_active_population` |
| Employed population | `employed_population` |
| Unemployed population | `unemployed_population` |
| Employed in the informal sector | `informal_sector_population` |

The main table for analysis is the `staging.stg_employment_observations` view:

```sql
SELECT indicator_code, geo_name, period_start, persons
FROM staging.stg_employment_observations
WHERE geo_code = '00'
ORDER BY period_start DESC;
```

## Getting started

**Requirements:** Python 3, Docker, and an INEGI API token ([get one here](https://www.inegi.org.mx/servicios/api_indicadores.html)).

```bash
# 1. Install dependencies
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure: add your INEGI_TOKEN and a POSTGRES_PASSWORD
cp .env.example .env

# 3. Start PostgreSQL (port 5434)
docker compose up -d

# 4. Run the pipeline
python -m src.extract.inegi_client
python -m src.load.to_postgres
python -m src.transform.run_sql
```

## Project structure

```
config/indicators.yml   Indicators to download (single source of truth)
src/extract/            INEGI API client
src/load/               JSON -> raw.inegi_observations
src/transform/          Runs the SQL layers and checks
sql/raw/                Raw table definition
sql/staging/            Reference tables and the staging view
sql/checks/             Data quality checks
data/raw/               Downloaded JSON (not versioned)
```

## Data quality checks

Each check in `sql/checks/` returns the rows that break a rule; the transform step fails if any returns rows.

- **Unmapped codes:** indicator or area with no reference name.
- **Duplicate keys:** more than one row per indicator / area / quarter.
- **Invalid values:** negative counts, non-quarterly periods, non-integer values, or missing values.

Q2 2020 has no data because ENOE fieldwork was suspended during COVID-19. Those rows are kept with `is_missing = true`, and this is the only gap the checks allow.

## Adding an indicator

Add it to `config/indicators.yml` and run the three steps again. Nothing else needs to change.

```yaml
- id: "6200093960"            # INEGI indicator ID
  name: economically_active_population
  label: Población económicamente activa - 15 años y más
  source: BISE
  areas: ["0"]                # "0" = national + 32 states
```

The staging layer expects quarterly counts of persons. Rates will be computed in the marts layer, which is the next step of the project.

## License

[MIT](LICENSE)
