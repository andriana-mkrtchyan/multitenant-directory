import redis
import uuid

# =============================================================
# SessionService
# Manages user sessions in Redis.
# Key pattern: session:{token}
# TTL:         86400 seconds (24 hours)
# =============================================================

SESSION_TTL = 86400  # 24 hours

r = redis.Redis(host="localhost", port=6379, decode_responses=True)


class SessionService:

    def create_session(self, user_id: str, tenant_id: str,
                       role: str, ip_address: str) -> str:
        """
        Creates a new session in Redis when a user logs in.
        Returns the session token.
        """
        token = str(uuid.uuid4())
        key   = f"session:{token}"

        r.hset(key, mapping={
            "user_id":    user_id,
            "tenant_id":  tenant_id,
            "role":       role,
            "ip_address": ip_address
        })
        r.expire(key, SESSION_TTL)

        print(f"\n[SessionService] Session created")
        print(f"  token:     {token}")
        print(f"  user_id:   {user_id}")
        print(f"  tenant_id: {tenant_id}")
        print(f"  role:      {role}")
        print(f"  TTL:       {SESSION_TTL}s")
        return token

    def get_session(self, token: str) -> dict:
        """
        Looks up a session by token.
        Returns session data or None if expired/not found.
        """
        key  = f"session:{token}"
        data = r.hgetall(key)

        if not data:
            print(f"\n[SessionService] Session not found or expired: {token}")
            return None

        print(f"\n[SessionService] Session found")
        print(f"  user_id:   {data['user_id']}")
        print(f"  tenant_id: {data['tenant_id']}")
        print(f"  role:      {data['role']}")
        return data

    def delete_session(self, token: str):
        """
        Deletes a session on logout.
        """
        r.delete(f"session:{token}")
        print(f"\n[SessionService] Session deleted: {token}")
