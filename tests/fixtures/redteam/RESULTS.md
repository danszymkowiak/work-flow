# Redteam agent: sample decision results

`DECISION.md` is a Proposed record with three options for keeping user sessions;
`repo/app/sessions.py` is the code it touches.

## Run 1 (2026-12-12, Claude Code 2.1.346, `claude -p --plugin-dir plugins/work-flow`, lens `reversibility`)
Findings for all three options, including the recommended one (Option 2), each in the
`severity | evidence | failure scenario` format, with at most 3 per option and evidence as
`file:line` or quoted record text. No ranking or summary.

Verbatim output:

```
### Option 1. Sticky sessions at the load balancer
low | Record: "No code change; the balancer pins each user to one instance by cookie." / app/sessions.py:3 (`_SESSIONS` process-local dict) | Backing out takes only a balancer config change, and nothing about session data needs migrating. The cost to undo it comes later. Once pinning is relied on for a month, more per-instance state tends to collect beside `_SESSIONS`, such as the `"cart": []` already created at app/sessions.py:8. Each piece of state that assumes "same user, same process" must be found and moved before the pinning can be dropped. Until then, dropping it brings back the logout bug from the Context section, along with lost carts.

### Option 2. Redis session store
medium | app/sessions.py:8 (`{"user_id": ..., "roles": ..., "cart": []}`) | The dict's shape becomes a serialized format stored outside the process. After a month, the stored data includes live session state, including carts. Returning to in-memory storage, or moving to another store, means writing a format migration or accepting that every user is logged out and every cart is lost at cutover. Roles stored in the serialized blob will also outlast any rollback of role-handling code until the sessions expire.
medium | app/sessions.py:16-18 (`revoke_user` does a full scan over `_SESSIONS.items()`) | In Redis, a full scan is not a workable way to revoke a user, so in practice a secondary index (user_id -> token set) gets added. That index is a second persisted structure that must stay consistent with the sessions and be migrated or torn down on back-out. It also binds calling code to whatever revocation semantics the index offers.
low | Record: "lets us add instances freely" | Once more than two instances run on the strength of this option, reverting to Option 1 or to in-memory sessions is no longer a revert on its own. It also means scaling back down, or adding sticky routing, at the same moment.

### Option 3. Signed cookie sessions
high | Record: "Put the session data in a signed cookie; no server-side storage." / app/sessions.py:8 | Once issued, cookies live in clients' browsers and cannot be recalled. The cookie payload format and the signing key become a public interface that must be honored until the last cookie expires. Backing out means one of two things. The first is keeping code that reads old cookies, possibly with migration code to carry the `cart` into the new store. The second is rotating the key, which logs everyone out and drops every cart at once. This is close to a one-way door for the cookie's lifetime.
high | app/sessions.py:16-18 (`revoke_user` deletes server-side entries) | With no server-side storage, `revoke_user` cannot work as written. It gets removed, or replaced by a denylist, which reintroduces server state. If the option is reverted after a month, any cookie issued in that period, including its embedded `roles` (app/sessions.py:8), stays valid until it expires or the key is rotated. Rolling back the code does not roll back privileges already handed to clients.
medium | app/sessions.py:8 (`roles` and `cart` in the session payload) | Every later change to the session shape, such as renaming a field or changing the type of `roles`, has to stay backward compatible with cookies already in the wild. As a result, the shape chosen at adoption is hard to change for the cookie's lifetime, not just for the time it takes to deploy.
```

## Verdict
Meets the criterion. The other two lenses were not run on this fixture.
