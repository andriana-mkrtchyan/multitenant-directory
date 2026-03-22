
# =============================================================
# AnalyticsService
# Demonstrates read replica routing.
# Heavy SELECT queries go to the replica — never the primary.
# This protects the primary from analytics load.
# =============================================================

class AnalyticsService:

    def get_daily_report(self, replica_conn, tenant_id: str):
        """
        Generates a daily analytics report for a tenant.
        Runs entirely on the READ REPLICA.
        Primary is never touched.
        """
        print(f"\n[AnalyticsService] Generating daily report for '{tenant_id}'")
        print(f"  routing → READ REPLICA")

        cur = replica_conn.cursor()

        # Total transactions today
        cur.execute("""
            SELECT COUNT(*),
                   COALESCE(SUM(amount), 0)
            FROM billing_transactions
            WHERE tenant_id  = %s
              AND created_at >= NOW() - INTERVAL '1 day'
        """, (tenant_id,))
        count, total = cur.fetchone()

        # Transaction breakdown by type
        cur.execute("""
            SELECT type,
                   COUNT(*),
                   COALESCE(SUM(amount), 0)
            FROM billing_transactions
            WHERE tenant_id  = %s
              AND created_at >= NOW() - INTERVAL '1 day'
            GROUP BY type
        """, (tenant_id,))
        breakdown = cur.fetchall()

        # Current balance
        cur.execute("""
            SELECT balance
            FROM billing_accounts
            WHERE tenant_id = %s
        """, (tenant_id,))
        balance_row = cur.fetchone()
        balance     = float(balance_row[0]) if balance_row else 0.0

        cur.close()

        print(f"  transactions today: {count}")
        print(f"  total amount:       ${float(total):.2f}")
        print(f"  current balance:    ${balance:.2f}")

        if breakdown:
            print(f"  breakdown:")
            for row in breakdown:
                print(f"    {row[0]:<12} count={row[1]}  total=${float(row[2]):.2f}")

        return {
            "tenant_id":   tenant_id,
            "count":       count,
            "total":       float(total),
            "balance":     balance,
            "breakdown":   breakdown
        }
