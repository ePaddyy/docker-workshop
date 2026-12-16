# Data Engineering Workshop — Docker, PostgreSQL and Data Ingestion

## 1. Project overview

We built a data ingestion pipeline that:

1. Downloads NYC Yellow Taxi trip data.
2. Reads the data using Python and pandas.
3. Processes the data in chunks.
4. Loads the records into PostgreSQL.
5. Uses pgAdmin to inspect the database.
6. Uses Docker to containerize the ingestion script.
7. Uses Docker Compose to manage multiple services.

### Our final architecture

- PostgreSQL: stores the data.
- pgAdmin: provides a graphical interface for managing PostgreSQL.
- Ingestion: runs the Python data pipeline.
- Docker Compose: manages the services and their shared network.

---

## 2. Prepare the environment

We used WSL2 Ubuntu as our development environment.

Our project directory:

```text
Data_Engineering_Zoomcamp/
└── pipeline/
    ├── Dockerfile
    ├── compose.yaml
    ├── ingest_data.py
    ├── pyproject.toml
    ├── uv.lock
    └── .python-version
```

Navigate to the project:

```bash
cd ~/Data_Engineering_Zoomcamp/pipeline
```

Check Docker:

```bash
docker --version
docker compose version
```

We used `uv` to manage Python dependencies and the virtual environment.

Important distinction:

- WSL is our Linux development environment.
- uv manages our local Python project environment.
- Docker provides isolated environments for running applications.
- PostgreSQL runs inside a Docker container.

---

## 3. Run PostgreSQL

We used the official PostgreSQL image:

```text
postgres:18
```

The original Docker command was:

```bash
docker run -it --rm \
  -e POSTGRES_USER="root" \
  -e POSTGRES_PASSWORD="root" \
  -e POSTGRES_DB="ny_taxi" \
  -v ny_taxi_postgres_data:/var/lib/postgresql \
  -p 5432:5432 \
  postgres:18
```

### Explanation

- `docker run`: creates and starts a container.
- `-it`: interactive terminal.
- `--rm`: removes the container when it stops.
- `-e`: sets environment variables.
- `-v`: mounts a persistent named volume.
- `-p 5432:5432`: maps the host port to the container port.
- `postgres:18`: the image.

### Important concepts

The database is called `ny_taxi`.

The named volume is called `ny_taxi_postgres_data`.

The volume preserves database data even when the PostgreSQL container is removed.

The port mapping allows applications outside the container, such as pgcli running in WSL, to connect through:

```text
localhost:5432
```

---

## 4. Connect using pgcli

Install pgcli as a development dependency:

```bash
uv add --dev pgcli
```

Connect:

```bash
uv run pgcli -h localhost -p 5432 -u root -d ny_taxi
```

Password:

```text
root
```

Useful commands inside pgcli:

```sql
-- List tables
\dt

-- Create a test table
CREATE TABLE test (
    id INTEGER,
    name VARCHAR(50)
);

-- Insert a record
INSERT INTO test VALUES (1, 'Hello Docker');

-- Read the record
SELECT * FROM test;

-- Exit
\q
```

---

## 5. Explore the NYC Taxi dataset

We used NYC Yellow Taxi trip data.

The dataset contains information such as:

- Pickup and drop-off timestamps.
- Passenger count.
- Trip distance.
- Pickup and drop-off location IDs.
- Fare amount.
- Tip amount.
- Total amount.

We used pandas to read the dataset.

The original workshop explored the CSV data using a Jupyter notebook, while our later ingestion setup used the dataset format and script configuration from our working pipeline.

We used chunk processing to avoid loading the entire dataset into memory at once.

Example:

```python
df_iter = pd.read_csv(
    url,
    iterator=True,
    chunksize=100000
)

for df_chunk in df_iter:
    print(len(df_chunk))
```

A chunk size of 100,000 means we process up to 100,000 records at a time.

---

## 6. Load data into PostgreSQL

We used SQLAlchemy to create the database connection.

General connection structure:

```python
from sqlalchemy import create_engine

engine = create_engine(
    'postgresql+psycopg2://root:root@localhost:5432/ny_taxi'
)
```

The `psycopg2` driver is important because we explicitly selected it in our working configuration.

We used pandas `to_sql()` to write data into PostgreSQL.

```python
df_chunk.to_sql(
    name="yellow_taxi_data",
    con=engine,
    if_exists="append"
)
```

Important `if_exists` options:

- `replace`: drops and recreates the table.
- `append`: adds records to an existing table.
- `fail`: raises an error if the table already exists.

Our ingestion script creates the table using the first chunk and then appends the remaining chunks.

---

## 7. Create the reusable ingestion script

We converted the notebook into a Python script:

```bash
uv run jupyter nbconvert --to=script notebook.ipynb
mv notebook.py ingest_data.py
```

We then cleaned up the script and added command-line arguments using Click.

Our script accepts options such as:

```text
--pg-user
--pg-password
--pg-host
--pg-port
--pg-db
--year
--month
--chunksize
--target-table
```

Example of how we run it locally:

```bash
uv run python ingest_data.py \
  --pg-user=root \
  --pg-password=root \
  --pg-host=localhost \
  --pg-port=5432 \
  --pg-db=ny_taxi \
  --target-table=yellow_taxi_trips_2021_2 \
  --year=2021 \
  --month=2 \
  --chunksize=100000
```

Remember:

The exact option name is `--pg-password`, not `--pg-pass`, in our current script.

---

## 8. Install and configure pgAdmin

pgAdmin is a web-based database management interface.

We initially ran it using:

```bash
docker run -d \
  --name pgadmin \
  --network=pg-network \
  -e PGADMIN_DEFAULT_EMAIL="admin@admin.com" \
  -e PGADMIN_DEFAULT_PASSWORD="root" \
  -v pgadmin_data:/var/lib/pgadmin \
  -p 8085:80 \
  dpage/pgadmin4
```

Open:

```text
http://localhost:8085
```

Login:

```text
Email: admin@admin.com
Password: root
```

### Register the PostgreSQL server

In pgAdmin:

1. Right-click Servers.
2. Select Register → Server.
3. Give it a name, such as NY Taxi.
4. Open the Connection tab.

Connection settings:

```text
Host: beautiful_franklin
Port: 5432
Maintenance database: ny_taxi
Username: root
Password: root
```

The hostname above was our original PostgreSQL container name. It changed when we switched to Docker Compose.

---

## 9. Understand Docker networking

Containers need a network to communicate with one another.

We initially created a network:

```bash
docker network create pg-network
```

We connected PostgreSQL to it:

```bash
docker network connect pg-network beautiful_franklin
```

The important idea:

Containers on the same Docker network can communicate using their container names or network aliases.

For example:

```text
beautiful_franklin:5432
```

This was how our ingestion container reached PostgreSQL.

### Different connection locations

| Application | PostgreSQL hostname |
|---|---|
| WSL / pgcli | localhost |
| pgAdmin container on old network | beautiful_franklin |
| Containers on Compose network | pgdatabase |

---

## 10. Dockerize the ingestion script

We created a Dockerfile.

Our working configuration used:

```dockerfile
FROM python:3.13.10-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/

WORKDIR /code

ENV PATH="/code/.venv/bin:$PATH"

COPY "pyproject.toml" "uv.lock" ".python-version" ./

RUN uv sync --locked

COPY ingest_data.py .

ENTRYPOINT ["python", "ingest_data.py"]
```

### What each instruction does

- `FROM`: chooses the base image.
- `COPY --from`: copies the uv executable from its official image.
- `WORKDIR`: sets the working directory inside the image.
- `ENV`: makes the virtual environment executable available through PATH.
- `COPY`: copies project files into the image.
- `RUN`: executes a command while building the image.
- `ENTRYPOINT`: defines the default program that runs when the container starts.

We built the image:

```bash
docker build -t taxi_ingest:v001 .
```

Here:

- `taxi_ingest` is the image name.
- `v001` is its tag.
- `.` means the current directory is the build context.

---

## 11. Run the ingestion container

Before Docker Compose, we ran the ingestion container manually:

```bash
docker run -it \
  --network=pg-network \
  taxi_ingest:v001 \
  --pg-user=root \
  --pg-password=root \
  --pg-host=beautiful_franklin \
  --pg-port=5432 \
  --pg-db=ny_taxi \
  --target-table=yellow_taxi_trips_2021_2 \
  --year=2021 \
  --month=2 \
  --chunksize=100000
```

Important:

The `--network` option lets the ingestion container communicate with PostgreSQL.

The hostname must match the PostgreSQL container's name or network alias.

Our ingestion script replaces the target table when it starts. Be careful when re-running it.

---

## 12. Introduce Docker Compose

Docker Compose lets us define multiple containers in one YAML file.

Instead of running multiple complex `docker run` commands, we define our services once.

We created:

```text
compose.yaml
```

Our configuration initially contained two services:

- pgdatabase
- pgadmin

We reused our existing volumes:

```yaml
services:
  pgdatabase:
    image: postgres:18
    environment:
      - POSTGRES_USER=root
      - POSTGRES_PASSWORD=root
      - POSTGRES_DB=ny_taxi
    volumes:
      - "ny_taxi_postgres_data:/var/lib/postgresql"
    ports:
      - "5432:5432"

  pgadmin:
    image: dpage/pgadmin4
    environment:
      - PGADMIN_DEFAULT_EMAIL=admin@admin.com
      - PGADMIN_DEFAULT_PASSWORD=root
    volumes:
      - "pgadmin_data:/var/lib/pgadmin"
    ports:
      - "8085:80"

volumes:
  ny_taxi_postgres_data:
    external: true
  pgadmin_data:
    external: true
```

### Why external volumes?

We had already created:

- `ny_taxi_postgres_data`
- `pgadmin_data`

The `external: true` setting tells Compose to reuse those existing volumes.

This allowed us to retain our database and pgAdmin configuration.

### Validate the YAML

```bash
docker compose config
```

This checks the configuration and displays how Compose interprets it.

---

## 13. Switch to Docker Compose

Our old PostgreSQL and pgAdmin containers were using ports 5432 and 8085.

We stopped them:

```bash
docker stop beautiful_franklin pgadmin
```

Then started the services through Compose:

```bash
docker compose up -d
```

Check their status:

```bash
docker compose ps
```

To include stopped containers:

```bash
docker compose ps -a
```

Compose created:

```text
pipeline-pgdatabase-1
pipeline-pgadmin-1
```

It also created a network:

```text
pipeline_default
```

The important thing is that containers can now discover each other using service names.

Our new PostgreSQL hostname is:

```text
pgdatabase
```

### Fix the saved pgAdmin connection

Our old pgAdmin connection still referred to:

```text
beautiful_franklin
```

That caused the error:

```text
failed to resolve host 'beautiful_franklin'
```

We fixed it by editing the server connection in pgAdmin.

New hostname:

```text
pgdatabase
```

Other connection settings remained the same.

---

## 14. Add ingestion to Docker Compose

We added a third service to `compose.yaml`:

```yaml
  ingestion:
    build:
      context: .
      dockerfile: Dockerfile
    image: taxi_ingest:v001
    depends_on:
      - pgdatabase
    command:
      - "--pg-user=root"
      - "--pg-password=root"
      - "--pg-host=pgdatabase"
      - "--pg-port=5432"
      - "--pg-db=ny_taxi"
      - "--target-table=yellow_taxi_trips_2021_2"
      - "--year=2021"
      - "--month=2"
      - "--chunksize=100000"
```

The full file now has three services:

1. `pgdatabase`
2. `pgadmin`
3. `ingestion`

### Explanation

`build` tells Compose how to build the image.

`context: .` means the current directory.

`dockerfile: Dockerfile` identifies the Dockerfile.

`image` assigns the image a name.

`depends_on` tells Compose to start PostgreSQL before starting ingestion. It does not guarantee PostgreSQL is ready to accept connections.

`command` supplies the arguments to our Python script.

Notice:

```text
--pg-host=pgdatabase
```

This is the Compose service name, not the old random container name.

### Build through Compose

```bash
docker compose config
```

Then:

```bash
docker compose build ingestion
```

### Run ingestion through Compose

```bash
docker compose up ingestion
```

We encountered this error:

```text
Error: No such option '--pg-pass'.
Did you mean '--pg-password'?
```

We fixed it by changing the argument to:

```yaml
- "--pg-password=root"
```

Then we ran:

```bash
docker compose up ingestion
```

Our script successfully created the table and inserted the records.

The ingestion container finished with:

```text
Exited (0)
```

Exit code 0 means successful completion.

---

## 15. Verify the data

We opened pgAdmin and checked:

```text
Servers
  → NY Taxi
    → Databases
      → ny_taxi
        → Schemas
          → public
            → Tables
```

We found:

```text
yellow_taxi_trips_2021_2
```

We used SQL to verify the records:

```sql
SELECT COUNT(*)
FROM yellow_taxi_trips_2021_2;
```

We also inspected sample records:

```sql
SELECT *
FROM yellow_taxi_trips_2021_2
LIMIT 5;
```

The data was successfully loaded.

---

## 16. Important Docker Compose commands

```bash
# Start services in foreground
docker compose up

# Start services in background
docker compose up -d

# Stop and remove Compose containers and network
docker compose down

# Show running services
docker compose ps

# Show all services, including exited containers
docker compose ps -a

# Show logs
docker compose logs

# Follow ingestion logs
docker compose logs -f ingestion

# Build a particular service
docker compose build ingestion

# Validate YAML
docker compose config
```

### Important warning about volumes

This command:

```bash
docker compose down
```

stops and removes Compose containers and its network, but preserves named volumes.

This command:

```bash
docker compose down -v
```

also removes Compose-managed volumes.

Our two volumes were declared external, so Compose does not remove them through `down -v`. However, avoid removing them manually unless you intentionally want to delete your stored data.

---

## 17. Common errors and solutions

### Error 1: Hostname does not resolve

Example:

```text
failed to resolve host 'beautiful_franklin'
```

Cause: The hostname no longer matches the current Docker network.

Solution: Use the Compose service name:

```text
pgdatabase
```

### Error 2: Port already allocated

Cause: Another container is already using the host port.

Check:

```bash
docker ps
```

Stop the conflicting container if appropriate.

### Error 3: No such option

Example:

```text
No such option '--pg-pass'
```

Cause: The command-line argument does not match the option defined in the Python script.

Check:

```bash
python ingest_data.py --help
```

Use the exact option name.

### Error 4: Container exits with code 1 or 2

Check:

```bash
docker compose ps -a
docker compose logs ingestion
```

Exit code 0 means success. Non-zero means the process encountered an error.

### Error 5: pgAdmin cannot connect

Check:

- PostgreSQL is running.
- Both services are on the same Docker network.
- Hostname is `pgdatabase`.
- Port is `5432`.
- Database is `ny_taxi`.
- Username and password are correct.

### Error 6: Buildx warning

Example:

```text
buildx Docker CLI plugin not found
```

Docker may fall back to the classic builder. This is a warning, not necessarily a build failure. Check whether the image was successfully built.

---

## 18. Troubleshooting checklist

When something goes wrong, work through these questions:

1. Am I in the correct project directory?
2. Is Docker running?
3. Does `docker compose config` succeed?
4. Are the services running?
5. Is the correct port mapped?
6. Are the containers on the same network?
7. Am I using the correct hostname?
8. Does my Python script accept the command-line arguments?
9. What do the container logs say?
10. Did the data actually reach PostgreSQL?

Useful diagnostic commands:

```bash
docker ps -a
docker images
docker network ls
docker volume ls
docker compose ps -a
docker compose logs
```

---

## 19. What we learned

By completing this workshop, we practised:

- Linux project navigation.
- Python dependency management with uv.
- PostgreSQL database setup.
- Database connections.
- Reading and processing large datasets in chunks.
- Loading data with pandas and SQLAlchemy.
- Creating reusable command-line scripts with Click.
- Building Docker images.
- Running containers.
- Docker networking.
- Port mapping.
- Persistent volumes.
- Docker Compose.
- Troubleshooting and data verification.

### Final architecture

```text
                 NYC Taxi Dataset
                         |
                         v
                Python Ingestion
                         |
                         v
                 Docker Container
                         |
                         v
                  PostgreSQL
                         |
                         v
                    ny_taxi
                         |
                         v
          yellow_taxi_trips_2021_2

                 pgAdmin
                    |
                    v
              PostgreSQL

       Docker Compose manages the services
```

**Important:** The database, pgAdmin and ingestion process have different responsibilities. PostgreSQL stores the data, pgAdmin helps us manage it, and ingestion moves data into the database.
