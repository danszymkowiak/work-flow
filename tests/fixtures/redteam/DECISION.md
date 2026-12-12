# Decision: where to keep user sessions

- **Status:** Proposed

## Context
Sessions are kept in process memory (`app/sessions.py`). The app now runs on two instances
behind a load balancer, so a user whose request lands on the other instance is logged out.

## Options
1. **Sticky sessions at the load balancer.** No code change; the balancer pins each user to one
   instance by cookie.
2. **Redis session store.** Replace the in-memory dict with Redis; sessions survive restarts.
3. **Signed cookie sessions.** Put the session data in a signed cookie; no server-side storage.

## Recommendation
Option 2: it is the usual setup and lets us add instances freely.

## Decision
