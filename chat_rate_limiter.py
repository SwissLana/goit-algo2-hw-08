import random
from typing import Dict
import time
from collections import deque


class SlidingWindowRateLimiter:
    def __init__(self, window_size: int = 10, max_requests: int = 1):
        self.window_size = int(window_size)
        self.max_requests = int(max_requests)
        # user_id -> deque[timestamps]
        self._history: Dict[str, deque] = {}

    def _cleanup_window(self, user_id: str, current_time: float) -> None:
        """
        Очищає вікно користувача. 
        Викидаємо з черги всі таймштампи, що вийшли за межі вікна [current_time - window_size, current_time].
        Якщо після чистки у користувача немає подій — прибираємо і сам запис.
        """ 
        dq = self._history.get(user_id)
        if not dq:
            return

        boundary = current_time - self.window_size
        # Видаляємо зліва (найстаріші), поки вони за межами вікна
        while dq and dq[0] <= boundary:
            dq.popleft()

        # Якщо у вікні нічого не лишилось — видаляємо користувача з історії 
        if not dq:
            self._history.pop(user_id, None)

    def can_send_message(self, user_id: str) -> bool:
        """
        Перевіряє, чи може користувач надіслати повідомлення.
        True, якщо у вікні менше ніж max_requests подій (після очищення вікна).
        Перше повідомлення завжди True (бо історії ще немає).
        """
        now = time.time()
        self._cleanup_window(user_id, now)
        dq = self._history.get(user_id)

        if dq is None:
            return True

        return len(dq) < self.max_requests

    def record_message(self, user_id: str) -> bool:
        """
        Записує повідомлення користувача. 
        Якщо можна відправити — записуємо таймштамп і повертаємо True.
        Інакше нічого не записуємо і повертаємо False.
        """
        now = time.time()
        self._cleanup_window(user_id, now)

        if self.can_send_message(user_id):
            # створюємо чергу за потреби
            if user_id not in self._history:
                self._history[user_id] = deque()
            self._history[user_id].append(now)
            return True

        return False

    def time_until_next_allowed(self, user_id: str) -> float:
        """
        Скільки секунд чекати до наступного дозволеного повідомлення.
        Якщо можна відправити зараз — повертаємо 0.0. 
        Логіка: коли ліміт вичерпано, чекаємо поки найстаріший запис у вікні вийде за межі вікна. 
        """
        now = time.time()
        self._cleanup_window(user_id, now)
        dq = self._history.get(user_id)

        if dq is None or len(dq) < self.max_requests:
            return 0.0

        oldest_in_window = dq[0]
        wait = (oldest_in_window + self.window_size) - now
        return max(0.0, wait)

# Демонстрація роботи
def test_rate_limiter():
    # Створюємо rate limiter: вікно 10 секунд, 1 повідомлення
    limiter = SlidingWindowRateLimiter(window_size=10, max_requests=1)

    # Симулюємо потік повідомлень від користувачів (послідовні ID від 1 до 20)
    print("\n=== Симуляція потоку повідомлень ===")
    for message_id in range(1, 11):
        # Симулюємо різних користувачів (ID від 1 до 5)
        user_id = message_id % 5 + 1

        result = limiter.record_message(str(user_id))
        wait_time = limiter.time_until_next_allowed(str(user_id))

        print(f"Повідомлення {message_id:2d} | Користувач {user_id} | "
              f"{'✓' if result else f'× (очікування {wait_time:.1f}с)'}")

        # Невелика затримка між повідомленнями для реалістичності
        # Випадкова затримка від 0.1 до 1 секунди
        time.sleep(random.uniform(0.1, 1.0))

    # Чекаємо, поки вікно очиститься
    print("\nОчікуємо 4 секунди...")
    time.sleep(4)

    print("\n=== Нова серія повідомлень після очікування ===")
    for message_id in range(11, 21):
        user_id = message_id % 5 + 1
        result = limiter.record_message(str(user_id))
        wait_time = limiter.time_until_next_allowed(str(user_id))
        print(f"Повідомлення {message_id:2d} | Користувач {user_id} | "
              f"{'✓' if result else f'× (очікування {wait_time:.1f}с)'}")
        # Випадкова затримка від 0.1 до 1 секунди
        time.sleep(random.uniform(0.1, 1.0))

if __name__ == "__main__":
    test_rate_limiter()