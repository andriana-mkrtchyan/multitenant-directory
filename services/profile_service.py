import redis

# =============================================================
# ProfileService
# Manages profile cache in Redis.
# Key pattern: profile:{user_id}
# TTL:         300 seconds (5 minutes)
# Fields sourced from users + tenants tables (denormalized)
# =============================================================

PROFILE_TTL = 300  # 5 minutes

r = redis.Redis(host="localhost", port=6379, decode_responses=True)


class ProfileService:

    def set_profile(self, user_id: str, tenant_id: str, email: str,
                    name: str, role: str, status: str,
                    timezone: str, corp_plan: str):
        """
        Writes a user profile snapshot to Redis cache.
        Called after login or when cache expires.
        """
        key = f"profile:{user_id}"

        r.hset(key, mapping={
            "user_id":   user_id,
            "tenant_id": tenant_id,
            "email":     email,
            "name":      name,
            "role":      role,
            "status":    status,
            "timezone":  timezone,
            "corp_plan": corp_plan  # denormalized from tenants table
        })
        r.expire(key, PROFILE_TTL)

        print(f"\n[ProfileService] Profile cached")
        print(f"  key:       profile:{user_id}")
        print(f"  name:      {name}")
        print(f"  role:      {role}")
        print(f"  corp_plan: {corp_plan}")
        print(f"  TTL:       {PROFILE_TTL}s")

    def get_profile(self, user_id: str) -> dict:
        """
        Fetches profile from Redis cache.
        Returns profile data or None if cache is empty.
        If None — caller must query PostgreSQL and call set_profile().
        """
        key  = f"profile:{user_id}"
        data = r.hgetall(key)

        if not data:
            print(f"\n[ProfileService] Cache miss for user: {user_id}")
            print(f"  → must fetch from PostgreSQL and repopulate cache")
            return None

        print(f"\n[ProfileService] Cache hit for user: {user_id}")
        print(f"  name:      {data['name']}")
        print(f"  role:      {data['role']}")
        print(f"  corp_plan: {data['corp_plan']}")
        return data

    def invalidate_profile(self, user_id: str):
        """
        Deletes the profile cache for a user.
        Called when a user's profile or their tenant's plan changes.
        """
        r.delete(f"profile:{user_id}")
        print(f"\n[ProfileService] Cache invalidated for user: {user_id}")
