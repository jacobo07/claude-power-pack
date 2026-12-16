"""UWSRE fixture (intentionally vulnerable, CWE-862): a sensitive handler mutates state with no authorization call."""


def delete_account(request, store):
    store.pop(request["account_id"], None)
    return {"status": 204}


def read_profile(request, store):
    return {"status": 200, "body": store.get(request["account_id"])}
