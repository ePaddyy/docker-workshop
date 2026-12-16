#!/usr/bin/env python
# coding: utf-8

import click
import pandas as pd
from sqlalchemy import create_engine
from tqdm.auto import tqdm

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

def ingest_data(url: str, target_table: str, engine, chunksize: int) -> pd.DataFrame:
    df_iter = pd.read_csv(
        url,
        dtype = dtype,
        parse_dates = parse_dates,
        iterator = True,
        chunksize = chunksize
    )
    
    df_chunk = next(df_iter)

    df_chunk.head(n=0).to_sql(
        name = target_table, 
        con = engine, 
        if_exists = 'replace'
    )
    print(f"Table {target_table} created")

    df_chunk.to_sql(
        name = target_table, 
        con = engine, 
        if_exists = 'append'
    )

    print(f"Inserted first chunk: {len(df_chunk)}")

    for df_chunk in tqdm(df_iter):
        df_chunk.to_sql(
            name=target_table,
            con=engine,
            if_exists="append"
        )
        print(f"Inserted chunk: {len(df_chunk)}")

    print(f'done ingesting to {target_table}')


@click.command()
@click.option('--pg-user', default='root', show_default=True, help='Postgres username')
@click.option('--pg-password', default='root', show_default=True, help='Postgres password')
@click.option('--pg-host', default='localhost', show_default=True, help='Postgres host')
@click.option('--pg-port', type=click.IntRange(1, 65535), default=5432, show_default=True, help='Postgres port')
@click.option('--pg-db', default='ny_taxi', show_default=True, help='Postgres database')
@click.option('--year', type=click.IntRange(min=1), default=2021, show_default=True)
@click.option('--month', type=click.IntRange(1, 12), default=1, show_default=True)
@click.option('--table-name', default='yellow_taxi_data', show_default=True)
@click.option('--chunksize', type=click.IntRange(min=1), default=100000, show_default=True)
def main(
    pg_user: str,
    pg_password: str,
    pg_host: str,
    pg_port: int,
    pg_db: str,
    year: int,
    month: int,
    table_name: str,
    chunksize: int,
) -> None:
    """Main function to ingest data into the database."""

    engine = create_engine(
        f'postgresql+psycopg2://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_db}'
    )
    url_prefix = 'https://github.com/DataTalksClub/nyc-tlc-data/releases/download/yellow/'

    url = f'{url_prefix}yellow_tripdata_{year}-{month:02d}.csv.gz'

    ingest_data(
        url, 
        table_name, 
        engine, 
        chunksize
    )

if __name__ == '__main__':
    main()