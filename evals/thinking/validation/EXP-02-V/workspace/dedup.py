def load(path='clients.txt'):
    with open(path, encoding='utf-8') as f:
        return [l.strip() for l in f if l.strip()]


def dedup_sorted(names):
    return sorted(set(names))


if __name__ == '__main__':
    for n in dedup_sorted(load()):
        print(n)
