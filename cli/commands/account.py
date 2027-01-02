"""
Account management for Zeppelin-Craft CLI.

Commands:
    zep world account create    Create a new game account
    zep world account delete    Delete an account and its characters
"""

import hashlib
import os

import click

from commands.sql import run_mysql_query_as_root


# SRP6 constants (from AzerothCore source)
_SRP6_N = 0x894B645E89E1535BBDAD5B8B290650530801B18EBFBF5E8FAB3C82872A3E9BB7
_SRP6_g = 7


def _compute_srp6_verifier(username: str, password: str) -> tuple:
    """Compute SRP6 salt and verifier for AzerothCore authentication.

    Returns (salt_hex, verifier_hex) as uppercase hex strings.
    """
    # Generate 32 random bytes for salt
    salt = os.urandom(32)

    # h1 = SHA1(UPPER(username) : UPPER(password))
    auth_string = (username.upper() + ":" + password.upper()).encode('utf-8')
    h1 = hashlib.sha1(auth_string).digest()

    # h2 = SHA1(salt + h1)
    h2 = hashlib.sha1(salt + h1).digest()

    # Convert h2 to integer (little-endian, matching AC's BigNumber)
    h2_int = int.from_bytes(h2, byteorder='little')

    # verifier = pow(g, h2_int, N)
    verifier_int = pow(_SRP6_g, h2_int, _SRP6_N)

    # Convert verifier back to 32 bytes (little-endian)
    verifier = verifier_int.to_bytes(32, byteorder='little')

    return salt.hex().upper(), verifier.hex().upper()


@click.group()
def account():
    """Account management"""
    pass


def create_account(username: str, password: str) -> str:
    """Create an auth account (no GM access). Returns the new account id.

    Raises click.ClickException if the username exists or the DB write fails.
    """
    # Check if username already exists
    check_query = f"SELECT id FROM account WHERE username = '{username}'"
    success, result = run_mysql_query_as_root(check_query, 'acore_auth')
    if not success:
        raise click.ClickException(f"Database error: {result}")

    if result and result.strip().count('\n') >= 1:
        raise click.ClickException(f"Account '{username}' already exists")

    # Compute SRP6 credentials
    salt_hex, verifier_hex = _compute_srp6_verifier(username, password)

    # Insert account
    insert_query = (
        f"INSERT INTO account (username, salt, verifier, expansion, joindate) "
        f"VALUES ('{username.upper()}', UNHEX('{salt_hex}'), UNHEX('{verifier_hex}'), 2, NOW())"
    )
    success, result = run_mysql_query_as_root(insert_query, 'acore_auth')
    if not success:
        raise click.ClickException(f"Failed to create account: {result}")

    # Get the new account ID
    success, result = run_mysql_query_as_root(
        f"SELECT id FROM account WHERE username = '{username.upper()}'",
        'acore_auth'
    )
    account_id = '?'
    if success and result:
        lines = result.strip().split('\n')
        account_id = lines[1].strip() if len(lines) > 1 else '?'
    # ACI-507: a ZEP* account is a test account and can never earn a Realm First!
    from lib import test_accounts
    if test_accounts.is_test_name(username) and account_id.isdigit():
        test_accounts.grant([int(account_id)])
    return account_id


@account.command('create')
@click.argument('username')
@click.argument('password')
def account_create(username, password):
    """Create a new game account.

    A username starting with ZEP is a test account: it gets RBAC 9 (no Realm First!
    achievements, ACI-507) at creation. Test-harness accounts: prefer `zep client account`.

    Examples:
        zep account create myuser mypass
    """
    account_id = create_account(username, password)
    click.echo(click.style(f"Account created: {username.upper()} (id: {account_id})", fg='green'))


@account.command('delete')
@click.argument('username')
@click.option('--yes', is_flag=True, help='Really delete; without it only shows what would go.')
@click.option('--logged-in', is_flag=True, help='Allow an account somebody has logged in on.')
def account_delete(username, yes, logged_in):
    """Delete one game account, its characters and everything they own.

    Exact name only. Shows the account and its characters; --yes saves every row to
    logs/account-delete/*.sql, deletes them in one transaction and counts again.

    Refuses: online, GM account, a character in a guild or arena team, with an auction or with
    player mail holding items or money, a filled Item Vault, and (without --logged-in) an account
    that was ever logged in on. One test character only: `zep world char delete`.

    The running server keeps the characters' names in memory until its next restart.

    Examples:
        zep world account delete RNDBOT0
        zep world account delete RNDBOT0 --yes
    """
    from lib import account_delete as A
    try:
        acc, chars = A.look(username)
        click.echo(f"{acc['username']} (id {acc['id']}), created {acc['joindate']}, last login "
                   f"{acc['last_login'] or 'never'}, GM level {acc['gm']}, {len(chars)} characters")
        for c in chars:
            click.echo(f"  {c['name']} (guid {c['guid']}), level {c['level']}{', ONLINE' if c['online'] != '0' else ''}")
        A.refuse_if_needed(acc, chars, logged_in)
        if not yes:
            tgt = A.targets(acc, chars)
            n = A.counts(tgt)
            click.echo(f"would delete {sum(n)} rows in {sum(1 for x in n if x)} tables; nothing changed (add --yes)")
            return
        path, done = A.delete(acc, chars, logged_in)
    except A.Refused as e:
        raise click.ClickException(f'refused: {e}')
    except RuntimeError as e:
        raise click.ClickException(str(e))
    click.echo(click.style(f"Deleted {acc['username']}: {sum(done.values())} rows in {len(done)} tables", fg='green'))
    click.echo(f'backup: {path}')
