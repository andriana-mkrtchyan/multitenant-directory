import uuid
from sharding.shard_router       import ShardRouter
from replication.db_router        import DatabaseRouter
from services.billing_service     import BillingService
from services.analytics_service   import AnalyticsService
from services.session_service     import SessionService
from services.profile_service     import ProfileService


# =============================================================
# Full Demo — db + schema + replication
# =============================================================

def demo_sharding():
    router = ShardRouter()
    tenants = [
        "company1", "company2", "company3",
        "company4", "company5", "company6",
        "company7", "company8", "company9"
    ]

    print("=" * 55)
    print(" Shard Routing Demo")
    print("=" * 55)
    for tenant_id in tenants:
        shard_index = router.get_shard_index(tenant_id)
        print(f"  {tenant_id:<20} → shard {shard_index}")


def demo_replication():
    print("\n" + "=" * 55)
    print(" Replication Demo")
    print("=" * 55)

    router     = ShardRouter()
    tenant_id  = "company1"

    # get shard connection for this tenant
    shard_index  = router.get_shard_index(tenant_id)
    primary_conn = router.get_connection(tenant_id)
    db_router    = DatabaseRouter(shard_index, primary_conn)

    # seed tenant + billing account on primary
    print("\n[Setup] Seeding tenant and billing account on primary...")
    conn = db_router.get_primary()
    cur  = conn.cursor()
    conn.autocommit = True

    tenant_id_uuid  = str(uuid.uuid4())
    account_id_uuid = str(uuid.uuid4())
    user_id_uuid    = str(uuid.uuid4())

    cur.execute("""
        INSERT INTO tenants (tenant_id, name, slug, corp_plan, status)
        VALUES (%s, 'Company One', 'company1', 'pro', 'active')
        ON CONFLICT DO NOTHING
    """, (tenant_id_uuid,))

    cur.execute("""
        INSERT INTO billing_accounts
            (account_id, tenant_id, balance, currency, status, billing_email)
        VALUES (%s, %s, 500.00, 'USD', 'active', 'billing@company1.com')
        ON CONFLICT DO NOTHING
    """, (account_id_uuid, tenant_id_uuid))

    cur.execute("""
        INSERT INTO users
            (user_id, tenant_id, email, password_hash, name, role, status)
        VALUES (%s, %s, 'admin@company1.com', 'hashed_pw', 'Admin User', 'admin', 'active')
        ON CONFLICT DO NOTHING
    """, (user_id_uuid, tenant_id_uuid))

    cur.close()
    print(f"  tenant_id:  {tenant_id_uuid}")
    print(f"  account_id: {account_id_uuid}")
    print(f"  user_id:    {user_id_uuid}")

    # ACID billing transaction on primary
    print("\n" + "=" * 55)
    print(" ACID Billing Transaction → PRIMARY")
    print("=" * 55)
    billing = BillingService()
    billing.charge_tenant(
        conn               = db_router.get_primary(),
        tenant_id          = tenant_id_uuid,
        billing_account_id = account_id_uuid,
        initiated_by       = user_id_uuid,
        amount             = 99.00,
        description        = "Pro plan charge"
    )

    # analytics report on replica
    print("\n" + "=" * 55)
    print(" Analytics Report → READ REPLICA")
    print("=" * 55)
    analytics    = AnalyticsService()
    replica_conn = db_router.get_replica()
    analytics.get_daily_report(replica_conn, tenant_id_uuid)
    replica_conn.close()
    primary_conn.close()


def demo_redis():
    print("\n" + "=" * 55)
    print(" Redis Demo")
    print("=" * 55)

    user_id   = str(uuid.uuid4())
    tenant_id = str(uuid.uuid4())

    # Session demo
    session_svc = SessionService()
    token       = session_svc.create_session(
        user_id    = user_id,
        tenant_id  = tenant_id,
        role       = "admin",
        ip_address = "192.168.1.10"
    )
    session_svc.get_session(token)
    session_svc.delete_session(token)
    session_svc.get_session(token)

    # Profile cache demo
    profile_svc = ProfileService()
    profile_svc.set_profile(
        user_id   = user_id,
        tenant_id = tenant_id,
        email     = "admin@company1.com",
        name      = "Admin User",
        role      = "admin",
        status    = "active",
        timezone  = "America/New_York",
        corp_plan = "pro"
    )
    profile_svc.get_profile(user_id)
    profile_svc.invalidate_profile(user_id)
    profile_svc.get_profile(user_id)


if __name__ == "__main__":
    demo_sharding()
    demo_replication()
    demo_redis()
