import psycopg2

DB_HOST     = "localhost"
DB_USER     = "postgres"
DB_PASSWORD = "1909"

SHARD_DATABASES = {
    0: "multitenant_shard_0",
    1: "multitenant_shard_1",
    2: "multitenant_shard_2"
}

SHARD_COUNT = 3

def get_primary_connection(shard_index: int = 0):
    return psycopg2.connect(
        host     = DB_HOST,
        port     = 5432,
        user     = DB_USER,
        password = DB_PASSWORD,
        dbname   = SHARD_DATABASES[shard_index]
    )

def get_replica_connection(shard_index: int = 0):
    return psycopg2.connect(
        host     = DB_HOST,
        port     = 5433,
        user     = DB_USER,
        password = DB_PASSWORD,
        dbname   = SHARD_DATABASES[shard_index]
    )