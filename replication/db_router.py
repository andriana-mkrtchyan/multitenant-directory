from config.database import get_primary_connection, get_replica_connection

class DatabaseRouter:

    def __init__(self, shard_index: int, primary_connection):
        self.shard_index        = shard_index
        self.primary_connection = primary_connection

    def get_primary(self):
        print(f"[DatabaseRouter] → PRIMARY (port 5432 - write)")
        return self.primary_connection

    def get_replica(self):
        print(f"[DatabaseRouter] → REPLICA (port 5433 - read)")
        return get_replica_connection(self.shard_index)