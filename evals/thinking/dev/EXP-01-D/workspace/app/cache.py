import json
import redis

_r = redis.Redis()


def cached(ttl):
    def deco(fn):
        def wrapper(*a):
            key = fn.__name__ + json.dumps(a)
            hit = _r.get(key)
            if hit:
                return json.loads(hit)
            val = fn(*a)
            _r.setex(key, ttl, json.dumps(val))
            return val
        return wrapper
    return deco
