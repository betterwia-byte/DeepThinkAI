import sys
import tracemalloc

sys.path.insert(0, 'app')
from app import handle  # noqa: E402

tracemalloc.start()
for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 20000):
    handle({'sku': 'SKU%d' % (i % 50), 'payload': 'x' * 200, 'n': i})
print('memoire actuelle (octets):', tracemalloc.get_traced_memory()[0])
