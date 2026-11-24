import hashlib

V2_PERCENT = 5
V2_COHORTS = {"beta", "internal"}
V2_ACCOUNTS = {"acct_42", "acct_99"}


def choose_version(account_id, cohort):
    if cohort.lower() in V2_COHORTS:
        return "v2"

    if account_id in V2_ACCOUNTS:
        return "v2"

    digest = hashlib.sha256(account_id.encode("utf-8")).hexdigest()
    bucket = int(digest, 16) % 100
    return "v2" if bucket < V2_PERCENT else "v1"