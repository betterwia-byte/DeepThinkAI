import time


def call_with_retry(fn, attempts=5, base=1.0):
    for a in range(attempts):
        try:
            return fn()
        except ConnectionError:
            time.sleep(base * 2 ** a)
    raise ConnectionError('abandon')
