import os
from flask import Flask, request
from google.cloud import bigquery
from google.cloud.sql.connector import Connector, IPTypes
import pg8000
import sqlalchemy

app = Flask(__name__)

# BigQuery configuration
BQ_PROJECT_ID = os.environ.get("BQ_PROJECT_ID")
BQ_DATASET_ID = os.environ.get("BQ_DATASET_ID")
BQ_TABLE_ID = os.environ.get("BQ_TABLE_ID")

# Cloud SQL configuration
DB_INSTANCE_CONNECTION_NAME = os.environ.get("DB_INSTANCE_CONNECTION_NAME")
DB_NAME = os.environ.get("DB_NAME")
DB_USER = os.environ.get("DB_USER")
DB_PASSWORD = os.environ.get("DB_PASSWORD")
DB_TABLE_NAME = os.environ.get("DB_TABLE_NAME")

def bq_type_to_pg_type(bq_type):
    """Maps BigQuery data types to PostgreSQL data types."""
    return {
        'STRING': 'VARCHAR',
        'BYTES': 'BYTEA',
        'INTEGER': 'INTEGER',
        'INT64': 'INTEGER',
        'FLOAT': 'FLOAT',
        'FLOAT64': 'FLOAT',
        'NUMERIC': 'NUMERIC',
        'BIGNUMERIC': 'NUMERIC',
        'BOOLEAN': 'BOOLEAN',
        'BOOL': 'BOOLEAN',
        'TIMESTAMP': 'TIMESTAMP',
        'DATE': 'DATE',
        'TIME': 'TIME',
        'DATETIME': 'TIMESTAMP',
        'GEOGRAPHY': 'GEOGRAPHY',
    }.get(bq_type, 'VARCHAR')


def getconn() -> pg8000.dbapi.Connection:
    """
    Initializes a connection pool for a Cloud SQL instance of Postgres.
    """
    connector = Connector()
    conn: pg8000.dbapi.Connection = connector.connect(
        DB_INSTANCE_CONNECTION_NAME,
        "pg8000",
        user=DB_USER,
        password=DB_PASSWORD,
        db=DB_NAME,
        ip_type=IPTypes.PUBLIC,
    )
    return conn

@app.route('/transfer-data', methods=['POST'])
def transfer_data():
    """
    Transfers data from BigQuery to Cloud SQL in batches.
    """
    try:
        # Initialize BigQuery client
        bq_client = bigquery.Client(project=BQ_PROJECT_ID)
        table_ref = bq_client.dataset(BQ_DATASET_ID).table(BQ_TABLE_ID)
        table = bq_client.get_table(table_ref)
        schema = table.schema

        # Initialize connection pool to Cloud SQL
        pool = sqlalchemy.create_engine(
            "postgresql+pg8000://",
            creator=getconn,
        )

        with pool.connect() as db_conn:
            # Check if table exists
            table_exists = db_conn.execute(
                sqlalchemy.text(f"SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = '{DB_TABLE_NAME}')")
            ).scalar()

            if not table_exists:
                column_defs = [f"{field.name} {bq_type_to_pg_type(field.field_type)}" for field in schema]
                create_table_stmt = f"CREATE TABLE {DB_TABLE_NAME} ({', '.join(column_defs)})"
                db_conn.execute(sqlalchemy.text(create_table_stmt))
                db_conn.commit()

            # Fetch and insert data in batches
            rows_iterator = bq_client.list_rows(table_ref, page_size=1000)
            for page in rows_iterator.pages:
                data_to_insert = [dict(row) for row in page]
                if data_to_insert:
                    columns = data_to_insert[0].keys()
                    stmt = sqlalchemy.text(f'INSERT INTO {DB_TABLE_NAME} ({", ".join(columns)}) VALUES ({", ".join([f":{col}" for col in columns])})')
                    db_conn.execute(stmt, data_to_insert)
                    db_conn.commit()

        return "Data transferred successfully.", 200

    except Exception as e:
        return f"An error occurred: {e}", 500

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
