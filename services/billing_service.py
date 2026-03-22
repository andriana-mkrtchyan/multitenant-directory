import uuid


# =============================================================
# BillingService
# Demonstrates ACID compliance for billing transactions.
# Both operations — INSERT transaction + UPDATE balance —
# happen inside one BEGIN/COMMIT block.
# If either fails, ROLLBACK undoes everything.
# =============================================================

class BillingService:

    def charge_tenant(self, conn, tenant_id: str, billing_account_id: str,
                      initiated_by: str, amount: float, description: str):
        """
        Charges a tenant by:
          1. INSERT a new row into billing_transactions
          2. UPDATE balance in billing_accounts
        Both steps are wrapped in one ACID transaction.
        """
        print(f"\n[BillingService] Charging tenant '{tenant_id}'")
        print(f"  amount:      -${amount}")
        print(f"  description: {description}")

        cur = conn.cursor()

        try:
            # BEGIN transaction
            conn.autocommit = False

            # Step 1 — get current balance
            cur.execute("""
                SELECT balance
                FROM billing_accounts
                WHERE account_id = %s AND tenant_id = %s
            """, (billing_account_id, tenant_id))

            row = cur.fetchone()
            if row is None:
                raise Exception("Billing account not found.")

            current_balance = float(row[0])
            new_balance     = current_balance - amount

            if new_balance < 0:
                raise Exception(
                    f"Insufficient balance. "
                    f"Current: ${current_balance}, charge: ${amount}"
                )

            print(f"  balance:     ${current_balance} → ${new_balance}")

            # Step 2 — INSERT into billing_transactions
            transaction_id = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO billing_transactions (
                    transaction_id,
                    tenant_id,
                    billing_account_id,
                    initiated_by,
                    type,
                    amount,
                    balance_after,
                    description,
                    status
                ) VALUES (%s, %s, %s, %s, 'charge', %s, %s, %s, 'completed')
            """, (
                transaction_id,
                tenant_id,
                billing_account_id,
                initiated_by,
                -amount,
                new_balance,
                description
            ))

            # Step 3 — UPDATE billing_accounts balance
            cur.execute("""
                UPDATE billing_accounts
                SET balance    = %s,
                    updated_at = NOW()
                WHERE account_id = %s AND tenant_id = %s
            """, (new_balance, billing_account_id, tenant_id))

            # COMMIT — both steps succeeded
            conn.commit()
            print(f"  [COMMITTED] transaction_id: {transaction_id}")
            return transaction_id

        except Exception as e:
            # ROLLBACK — undo everything if anything failed
            conn.rollback()
            print(f"  [ROLLED BACK] reason: {e}")
            return None

        finally:
            cur.close()
