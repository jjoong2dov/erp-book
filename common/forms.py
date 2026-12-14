import uuid


def new_request_key():
    return uuid.uuid4().hex
