#!/usr/bin/env python
# coding: utf-8

import click
import pandas as pd
from sqlalchemy import create_engine
from tqdm.auto import tqdm

year = 2021
month = 1
pg_user = "root"
pg_password = "root"
pg_host = "localhost"
pg_port = "5432"
pg_db = "ny_taxi"


dtype = {
    "VendorID": "Int64",
    "passenger_count": "Int64",
    "trip_distance": "float64",
    "RatecodeID": "Int64",
    "store_and_fwd_flag": "string",
    "PULocationID": "Int64",
    "DOLocationID": "Int64",
    "payment_type": "Int64",
    "fare_amount": "float64",
    "extra": "float64",
    "mta_tax": "float64",
    "tip_amount": "float64",
    "tolls_amount": "float64",
    "improvement_surcharge": "float64",
    "total_amount": "float64",
    "congestion_surcharge": "float64"
}

parse_dates = [
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime"
]

def ingest_data(
    url: str,
    target_name: str,
    engine,
    chunk_size: int
) -> None:

    df_iter = pd.read_csv(
        url,
        dtype = dtype,
        parse_dates = parse_dates,
        chunksize = chunk_size
    )

    df_chunk = next(df_iter)

    schema_query = pd.io.sql.get_schema(
        df_chunk,
        name = target_name,
        con = engine
    )

    print(f"Query to create table {target_name}:")
    print(schema_query)

    df_chunk.head(n = 0).to_sql(
        name = target_name,
        con = engine,
        if_exists = "replace",
        index = False
    )

    print(f"Table {target_name} created successfully.")

    df_chunk.to_sql(
        name = target_name,
        con = engine,
        if_exists = "append",
        index = False
    )

    print(f"Inserted first chunk: {len(df_chunk)}")

    for df_chunk in tqdm(df_iter):
        df_chunk.to_sql(
            name=target_name,
            con=engine,
            if_exists="append",
            index=False
        )

        print(f"Inserted chunk: {len(df_chunk)}")

    print(f"Data ingestion completed for table {target_name}.")

@click.command()
@click.option("--pg_user", default = "root", show_default = True, help = "Postgres username")
@click.option("--pg_password", default = "root", show_default = True, help = "Postgres password")
@click.option("--pg_host", default = "ny_taxi_db", show_default = True, help = "Postgres host")
@click.option("--pg_port", default = 5432, show_default = True, help = "Postgres port")
@click.option("--pg_db", default = "ny_taxi", show_default = True, help = "Postgres database")
@click.option("--year", default = 2021, show_default = True, help = "Year of the data")
@click.option("--month", default = 1, show_default = True, help = "Month of the data")
@click.option("--table_name", default = "yellow_taxi_data", show_default = True, help = "Name of the target table")
@click.option("--chunksize", default = 10000, show_default = True, help = "Size of each chunk to be inserted")


def main(
    pg_user: str,
    pg_password: str,
    pg_host: str,
    pg_port: int,
    pg_db: str,
    year: int,
    month: int,
    table_name: str,
    chunksize: int
) -> None:
    """Main function to ingest data into the database."""

    print("Starting data ingestion...")

    prefix = 'https://github.com/DataTalksClub/nyc-tlc-data/releases/download/yellow/'
    url = f'{prefix}/yellow_tripdata_{year}-{month:02d}.csv.gz'

    print(f"Data URL: {url}")

    engine = create_engine(
    f'postgresql+psycopg2://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_db}'
)

    with engine.connect() as connection:
        print("Connected to the database successfully!")

    ingest_data(
        url, 
        target_name = table_name, 
        engine = engine, 
        chunk_size = chunksize
    )

if __name__ == '__main__':
    main()