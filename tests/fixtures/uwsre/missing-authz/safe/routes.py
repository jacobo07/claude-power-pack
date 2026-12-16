"""UWSRE fixture (safe twin, CWE-862): the sensitive handler authorizes before it mutates."""


def require_role(request, role):
    if role not in request.get("roles", []):
        raise PermissionError(role)


def delete_account(request, store):
    require_role(request, "admin")
    store.pop(request["account_id"], None)
    return {"status": 204}


def read_profile(request, store):
    return {"status": 200, "body": store.get(request["account_id"])}
