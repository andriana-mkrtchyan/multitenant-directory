from config.database import get_primary_connection, SHARD_COUNT

class ShardRouter:

    def get_shard_index(self, tenant_id: str) -> int:
        return hash(tenant_id) % SHARD_COUNT

    def get_connection(self, tenant_id: str):
        shard_index = self.get_shard_index(tenant_id)
        print(f"[ShardRouter] tenant_id='{tenant_id}' → shard {shard_index}")
        return get_primary_connection(shard_index)