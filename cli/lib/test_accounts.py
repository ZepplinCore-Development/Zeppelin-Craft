"""Test accounts: what counts as one, and the flag every one of them must carry (ACI-507).

A test account is any auth account whose username starts with ZEP, or that holds RBAC 9.
RBAC 9 = "Cannot earn realm first achievements": the core (ACI-507, AchievementMgr::
CompletedAchievement) skips a Realm First! grant entirely for an account holding it, so a
test character never takes one from a real player. GM roles 1-3 carry it through role 194;
non-GM test accounts need it per account in auth.rbac_account_permissions.

Every creation path grants it: `zep client account`, `zep account create` (ZEP* names), and
`ensure()` re-applies it to every ZEP* account from `zep client test-flags`,
`zep world char test-setup` and the WoWChat test-character list job, which catches accounts
made in-game (`.account create`). Account permissions load at login: no restart needed.
"""
from __future__ import annotations

from typing import Iterable, List

PREFIX = 'ZEP'
TEST_RBAC = (9,)


def _rows(query: str) -> List[str]:
    from commands.sql import run_mysql_query_as_root
    ok, out = run_mysql_query_as_root(query, 'acore_auth')
    if not ok:
        raise RuntimeError(f'auth query failed: {out}')
    return [l for l in (out or '').strip().split('\n')[1:] if l.strip()]


def is_test_name(username: str) -> bool:
    return username.upper().startswith(PREFIX)


def ids() -> List[int]:
    """Every test account: ZEP* username or RBAC 9."""
    return sorted(int(x) for x in _rows(
        f"SELECT id FROM account WHERE username LIKE '{PREFIX}%' OR id IN (SELECT accountId FROM "
        f"rbac_account_permissions WHERE permissionId = {TEST_RBAC[0]} AND granted = 1)"))


def grant(account_ids: Iterable[int]) -> int:
    from commands.sql import run_mysql_query_as_root
    want = sorted({int(i) for i in account_ids})
    if not want:
        return 0
    values = ', '.join(f'({a}, {p}, 1, -1)' for a in want for p in TEST_RBAC)
    ok, out = run_mysql_query_as_root(
        f"REPLACE INTO rbac_account_permissions (accountId, permissionId, granted, realmId) VALUES {values}",
        'acore_auth')
    if not ok:
        raise RuntimeError(f'RBAC grant failed: {out}')
    return len(want)


def ensure() -> List[str]:
    """Grant the flags to every ZEP* account that lacks one. Returns the usernames fixed."""
    perms = ','.join(map(str, TEST_RBAC))
    rows = _rows(
        f"SELECT a.id, a.username FROM account a WHERE a.username LIKE '{PREFIX}%' AND "
        f"(SELECT COUNT(*) FROM rbac_account_permissions p WHERE p.accountId = a.id AND p.granted = 1 "
        f"AND p.permissionId IN ({perms})) < {len(TEST_RBAC)}")
    pairs = [r.split('\t') for r in rows]
    grant(int(i) for i, _ in pairs)
    return [u for _, u in pairs]
