import random
import time
from collections import OrderedDict
from typing import Dict, Tuple, List


class LRUCache:
    def __init__(self, capacity: int = 1000):
        self.capacity = int(capacity)
        self._od: OrderedDict[Tuple[int, int], int] = OrderedDict()

    # Метод для отримання значення з кешу 
    def get(self, key: Tuple[int, int]) -> int:
        if key not in self._od:
            return -1
        # позначаємо як нещодавно використаний
        self._od.move_to_end(key, last=True)
        return self._od[key]

    # Метод для додавання/оновлення значення в кеші 
    def put(self, key: Tuple[int, int], value: int) -> None:
        if key in self._od:
            self._od.move_to_end(key, last=True)
        self._od[key] = value
        if len(self._od) > self.capacity:
            # викидаємо найстаріший (least-recently-used)
            self._od.popitem(last=False)

    # Допоміжний метод для отримання списку ключів (для інвалідації) 
    def keys(self) -> List[Tuple[int, int]]:
        return list(self._od.keys())

    # Допоміжний метод для видалення ключа 
    def delete(self, key: Tuple[int, int]) -> None:
        self._od.pop(key, None)

# Генерація запитів (для бенчмарку) 
def make_queries(n, q, hot_pool=30, p_hot=0.95, p_update=0.03):
    hot = [(random.randint(0, n//2), random.randint(n//2, n-1))
           for _ in range(hot_pool)]
    queries = []
    for _ in range(q):
        if random.random() < p_update:        # ~3% Update
            idx = random.randint(0, n-1)
            val = random.randint(1, 100)
            queries.append(("Update", idx, val))
        else:                                 # ~97% Range
            if random.random() < p_hot:       # 95% «гарячі» діапазони
                left, right = random.choice(hot)
            else:                             # 5% випадкові діапазони
                left = random.randint(0, n-1)
                right = random.randint(left, n-1)
            queries.append(("Range", left, right))
    return queries

# Функції без кешу 
def range_sum_no_cache(array: List[int], left: int, right: int) -> int:
    return sum(array[left:right+1])

# Оновлення елемента масиву
def update_no_cache(array: List[int], index: int, value: int) -> None:
    array[index] = value

# Функції з кешем LRU 
def range_sum_with_cache(array: List[int], left: int, right: int, cache: LRUCache) -> int:
    key = (left, right)
    cached = cache.get(key)
    if cached != -1:
        return cached
    s = sum(array[left:right+1])
    cache.put(key, s)
    return s

# Оновлення елемента масиву з інвалідацією кешу 
def update_with_cache(array: List[int], index: int, value: int, cache: LRUCache) -> None:
    array[index] = value
    # інвалідація всіх ключів (L, R), що покривають index
    for key in cache.keys(): 
        L, R = key
        if L <= index <= R:
            cache.delete(key)

# Запуск бенчмарку без кешу 
def run_no_cache(array: List[int], queries) -> float:
    t0 = time.perf_counter()
    # Виконання запитів
    for typ, a, b in queries:
        if typ == "Range":
            _ = range_sum_no_cache(array, a, b)
        else: 
            update_no_cache(array, a, b)
    return time.perf_counter() - t0

# Функція для запуску бенчмарку з кешем 
def run_with_cache(array: List[int], queries, K: int = 1000) -> float:
    cache = LRUCache(capacity=K)
    t0 = time.perf_counter()
    for typ, a, b in queries:
        if typ == "Range":
            _ = range_sum_with_cache(array, a, b, cache)
        else:
            update_with_cache(array, a, b, cache)
    return time.perf_counter() - t0


def main():
    random.seed(42)  # відтворюваність результатів 
    n = 100_000      # розмір масиву 
    q = 50_000       # кількість запитів 

    # 1) Дані
    array1 = [random.randint(1, 100) for _ in range(n)]
    # один і той самий набір запитів для обох прогонів
    queries = make_queries(n, q, hot_pool=30, p_hot=0.95, p_update=0.03)

    # 2) Без кешу
    arr_no_cache = array1[:]
    t_no = run_no_cache(arr_no_cache, queries)

    # 3) З LRU-кешем
    arr_cache = array1[:]
    t_lruc = run_with_cache(arr_cache, queries, K=1000)

    # 4) Вивід результатів
    accel = (t_no / t_lruc) if t_lruc > 0 else float('inf')
    print(f"\nБез кешу : {t_no:6.2f} c")
    print(f"LRU-кеш  : {t_lruc:6.2f} c  (прискорення ×{accel:0.1f})\n")

if __name__ == "__main__":
    main()