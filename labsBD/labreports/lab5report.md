# Звіт з лабораторної роботи №5

## Загальна інформація

- **ПІБ студента:** Сасін П.В
- **Група:** ІПЗ-31
- **Предметна область:** Електронна бібліотека (продовження лабораторної роботи 4)
- **Рівень виконання:** 1 (самооцінка: 3, «задовільно»)
- **Середовище:** PostgreSQL у Supabase, схема `library`, SQL Editor

## Підготовка даних

На таблицях із кількома десятками рядків оптимізатор завжди обирає послідовне сканування, тому перед аналізом базу наповнено великим обсягом тестових даних. Після завантаження виконано `ANALYZE`.

| Таблиця | Кількість рядків |
|---------|------------------|
| `readers` | 100 012 |
| `books` | 20 014 |
| `borrowings` | 200 020 |

![Генерація тестових даних](../screenshots/05-fill.png)

Індекси з лабораторної роботи 4 (на зовнішніх ключах `borrowings.book_id`, `books.category_id` та інші) залишено без змін. Нові індекси цієї роботи створено на стовпцях `borrowings.due_at` (частковий індекс), `borrowings.reader_id` та `borrowings.borrowed_at`, щоб порівняти продуктивність до і після оптимізації.

## 1. Аналіз продуктивності запитів (EXPLAIN ANALYZE)

Для кожного запиту виконано `EXPLAIN (ANALYZE, BUFFERS)` до створення індексів. Кожен запит запускався двічі, для порівняння взято другий запуск (перший прогріває кеш).

### Запит 1. Прострочені видачі (найстаріші спочатку)

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT r.full_name, b.title, br.due_at, CURRENT_DATE - br.due_at AS days_overdue
FROM borrowings br
JOIN readers r ON r.reader_id = br.reader_id
JOIN books   b ON b.book_id   = br.book_id
WHERE br.returned_at IS NULL AND br.due_at < CURRENT_DATE
ORDER BY br.due_at
LIMIT 50;
```

План до індексу: `Parallel Seq Scan on borrowings` з фільтром за `returned_at IS NULL` і `due_at` (більшість рядків відкидається фільтром), далі `Sort` і `Gather Merge`. Execution Time: **29.985 мс**.

![Запит 1 до індексу](../screenshots/05-q1before.png)

### Запит 2. Історія видач одного читача

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT r.full_name, b.title, p.name AS publisher, br.borrowed_at, br.returned_at
FROM readers r
JOIN borrowings br ON br.reader_id = r.reader_id
JOIN books b       ON b.book_id = br.book_id
JOIN publishers p  ON p.publisher_id = b.publisher_id
WHERE r.reader_id = 25000
ORDER BY br.borrowed_at DESC;
```

План до індексу: **Parallel Seq Scan on borrowings з фільтром reader_id = 25000 (фільтром відкинуто 151 266 рядків), далі Index Scan using readers_pkey по таблиці readers, Index Scan using books_pkey і Index Scan using publishers_pkey. Execution Time: 32.015 мс**.

![Запит 2 до індексу](../screenshots/05-q2before.png)

### Запит 3. Популярність категорій за тиждень

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.name AS category, COUNT(*) AS loans
FROM borrowings br
JOIN books b      ON b.book_id = br.book_id
JOIN categories c ON c.category_id = b.category_id
WHERE br.borrowed_at BETWEEN '2026-06-01' AND '2026-06-07'
GROUP BY c.name
ORDER BY loans DESC;
```

План до індексу: `Parallel Seq Scan on borrowings` по всій таблиці, далі `Hash Join` з `books` і `categories`, групування та `Sort`. Execution Time: **27.122 мс**.

![Запит 3 до індексу](../screenshots/05-q3before.png)

## 2. Індекси

Скрипт `06_create_indexes.sql`:

```sql
-- Для запиту 1: частковий індекс лише по неповернених видачах
CREATE INDEX idx_borrowings_overdue ON borrowings (due_at) WHERE returned_at IS NULL;

-- Для запиту 2: пошук видач за читачем
CREATE INDEX idx_borrowings_reader ON borrowings (reader_id);

-- Для запиту 3: діапазон за датою видачі
CREATE INDEX idx_borrowings_borrowed_at ON borrowings (borrowed_at);

ANALYZE borrowings;
```

| Індекс | Запит | Обґрунтування |
|--------|-------|---------------|
| `idx_borrowings_overdue` | 1 | Частковий індекс малий (лише неповернені видачі), уже відсортований за `due_at`, а `LIMIT` дозволяє зупинитися після перших рядків |
| `idx_borrowings_reader` | 2 | Дуже вибіркова умова `reader_id = ...`: у читача лише кілька видач |
| `idx_borrowings_borrowed_at` | 3 | Помірно вибіркова умова (кілька відсотків таблиці), рядки розкидані, тому `Bitmap Heap Scan` |

### Результати після створення індексів

**Запит 1.** План змінився на `Index Scan using idx_borrowings_overdue`. Execution Time: **0.805 мс**.

![Запит 1 після індексу](../screenshots/05-afterq1.png)

**Запит 2.** План змінився на `Index Scan` по `idx_borrowings_reader`. Execution Time: **0.199 мс**.

![Запит 2 після індексу](../screenshots/05-afterq2.png)

**Запит 3.** План змінився на `Bitmap Heap Scan` по `idx_borrowings_borrowed_at`. Execution Time: **13.193 мс**.

![Запит 3 після індексу](../screenshots/05-afterq3.png)

### Порівняння

| Запит | План до → після | Час до, мс | Час після, мс | Покращення | Прискорення |
|-------|-----------------|-----------:|--------------:|-----------:|------------:|
| 1. Прострочені видачі | Parallel Seq Scan → Index Scan (`idx_borrowings_overdue`) | 29.985 | 0.805 | 97.3 % | у 37.2 раза |
| 2. Історія видач читача | Seq Scan → **[план]** (`idx_borrowings_reader`) | 32.661 | 0.199 | 99.4 % | у 164.1 раза |
| 3. Категорії за тиждень | Parallel Seq Scan → Bitmap Heap Scan (`idx_borrowings_borrowed_at`) | 27.122 | 13.193 | 51.4 % | у 2.1 раза |

Покращення обчислено як `(до − після) / до × 100 %`, прискорення як `до / після`.

**Пояснення результатів.**

- **Запит 1 (97.3 %).** Використано частковий індекс `idx_borrowings_overdue`. Він містить лише неповернені видачі, тому малий, а його записи вже відсортовані за `due_at`. Через це зникає окреме сортування, а `LIMIT 50` дозволяє зупинитися після перших 50 рядків, не читаючи решту таблиці.
- **Запит 2 (99.4 %).** Умова `reader_id = ...` дуже вибіркова: у читача лише кілька видач. B-дерево знаходить їх за кілька звернень до сторінок, а без індексу доводилося читати значно більше даних. Це найбільше прискорення з трьох.
- **Запит 3 (51.4 %, у 2.1 раза).** Виграш найменший. За тиждень вибираються тисячі рядків (приблизно 2 % таблиці), і вони розкидані по багатьох сторінках, бо дати згенеровано випадково. Тому `Bitmap Heap Scan` усе одно читає багато сторінок і виконує групування та з'єднання, і час залишається на рівні десятків мілісекунд. Індекс допоміг, але менше, ніж для вибіркових умов.

## 3. Представлення

### Представлення 1. Каталог книг

```sql
-- Представлення 1: повний каталог книг
CREATE VIEW v_book_catalog AS
SELECT b.book_id, b.title,
       string_agg(a.first_name || ' ' || a.last_name, ', ') AS authors,
       p.name AS publisher, c.name AS category, b.publish_year, b.file_format,
       COALESCE(rv.avg_rating, 0)     AS avg_rating,
       COALESCE(rv.reviews_count, 0)  AS reviews_count
FROM books b
JOIN book_authors ba ON ba.book_id = b.book_id
JOIN authors a       ON a.author_id = ba.author_id
JOIN publishers p    ON p.publisher_id = b.publisher_id
JOIN categories c    ON c.category_id = b.category_id
LEFT JOIN (SELECT book_id, ROUND(AVG(rating), 2) AS avg_rating, COUNT(*) AS reviews_count
           FROM reviews GROUP BY book_id) rv ON rv.book_id = b.book_id
GROUP BY b.book_id, p.name, c.name, rv.avg_rating, rv.reviews_count;
```

### Представлення 2. Активні видачі

```sql
-- Представлення 2: активні (не повернені) видачі зі статусом
DROP VIEW IF EXISTS v_active_loans;
CREATE VIEW v_active_loans AS
SELECT br.borrowing_id, r.full_name AS reader, b.title,
       br.borrowed_at, br.due_at,
       CASE WHEN br.due_at < CURRENT_DATE THEN 'прострочено' ELSE 'у строк' END AS status,
       GREATEST(CURRENT_DATE - br.due_at, 0) AS days_overdue
FROM borrowings br
JOIN readers r ON r.reader_id = br.reader_id
JOIN books b   ON b.book_id = br.book_id
WHERE br.returned_at IS NULL;

-- Перевірка
SELECT * FROM v_book_catalog WHERE category = 'Поезія' ORDER BY avg_rating DESC LIMIT 10;
SELECT status, COUNT(*) FROM v_active_loans GROUP BY status;
```

![Представлення v_active_loans](../screenshots/05-views.png)

Перше представлення (v_book_catalog) об'єднує п'ять таблиць (books, book_authors, authors, publishers, categories) та агрегує авторів через string_agg , а також додає середній рейтинг і кількість відгуків через `LEFT JOIN` із підзапитом. Це дозволяє отримати повну картку книги одним запитом.

Друге представлення (v_active_loans) містить логіку визначення статусу прострочення через `CASE` і `GREATEST`. Воно приховує запит із двома `JOIN` та умовою `WHERE`, тому звернення до нього зводиться до простого `SELECT`. Email читача в представлення навмисно не включено.

## 4. Тригер логування

Створено таблицю books_log і тригер, який записує кожну вставку та оновлення в таблиці books: тип операції, ідентифікатор запису, старі й нові значення у форматі JSONB, користувача й час.

```sql
CREATE TABLE books_log (
    log_id     SERIAL PRIMARY KEY,
    operation  VARCHAR(10) NOT NULL,
    book_id    INT,
    old_data   JSONB,
    new_data   JSONB,
    changed_by TEXT        NOT NULL DEFAULT current_user,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION log_book_changes() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO books_log (operation, book_id, new_data)
        VALUES ('INSERT', NEW.book_id, to_jsonb(NEW));
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO books_log (operation, book_id, old_data, new_data)
        VALUES ('UPDATE', NEW.book_id, to_jsonb(OLD), to_jsonb(NEW));
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_books_log
AFTER INSERT OR UPDATE ON books
FOR EACH ROW EXECUTE FUNCTION log_book_changes();

-- Перевірка
INSERT INTO books (title, isbn, publish_year, pages, file_format, publisher_id, category_id)
VALUES ('Тестова книга', '978-966-9999-99', 2025, 100, 'PDF', 1, 1);
UPDATE books SET pages = 150 WHERE isbn = '978-966-9999-99';
SELECT log_id, operation, book_id, old_data->>'pages' AS pages_before,
       new_data->>'pages' AS pages_after, changed_by, changed_at
FROM books_log ORDER BY log_id;
```

Після створення тригера виконано тестову вставку книги «Тестова книга» та оновлення кількості сторінок зі 100 до 150. У журналі з'явилися два записи: INSERT (для нього старе значення порожнє) і UPDATE (старе значення 100, нове 150), користувач postgres. Однакова часова мітка в обох записів пояснюється тим, що NOW() повертає час початку транзакції, а всі команди скрипту виконано в одній транзакції.

![Перевірка тригера](../screenshots/05-logs.png)

## 5. Користувач з обмеженими правами

Створено користувача `library_reader`, який може лише читати довідкові таблиці та два представлення. Доступу до таблиць `borrowings` і `books_log` він не має, а в таблиці `readers` бачить лише `reader_id` та `full_name`.

```sql
CREATE ROLE library_reader LOGIN PASSWORD 'reader_pass';

GRANT CONNECT ON DATABASE postgres TO library_reader;
GRANT USAGE ON SCHEMA library TO library_reader;

-- Довідкові таблиці та представлення: лише SELECT
GRANT SELECT ON library.books, library.authors, library.categories,
                library.book_authors, library.publishers TO library_reader;

-- Читач бачить ім'я, але не email (обмеження на колонки)
GRANT SELECT (reader_id, full_name) ON library.readers TO library_reader;

GRANT SELECT ON library.v_book_catalog, library.v_active_loans TO library_reader;
```

![Тестування](../screenshots/05-rolecreate.png)

### Документація прав доступу

| Об'єкт | `library_reader` | `postgres` (власник) |
|--------|-----------------|----------------------|
| База даних `postgres` | CONNECT | повний доступ |
| Схема `library` | USAGE | повний доступ |
| `books`, `authors`, `categories`, `book_authors`, `publishers` | SELECT | повний доступ |
| `v_book_catalog`, `v_active_loans` | SELECT | повний доступ |
| `readers` (лише `reader_id`, `full_name`) | SELECT на ці стовпці | повний доступ |
| `borrowings`, `books_log` | немає доступу | повний доступ |
| INSERT, UPDATE, DELETE на будь-яку таблицю | заборонено | дозволено |

Представлення виконуються з правами власника, тому `library_reader` бачить дані з `v_active_loans`, не маючи доступу до самої таблиці `borrowings`. Контактні дані читачів (email) у це представлення не входять, тому залишаються прихованими.

### Перевірка прав

Тестування виконано в SQL Editor перемиканням ролі командою `SET ROLE library_reader` (окреме підключення під цим користувачем не створювалося).

**Дозволені операції:**

```sql
SET ROLE library_reader;
SET search_path TO library;

SELECT title, authors FROM v_book_catalog LIMIT 5;
SELECT reader, title, status FROM v_active_loans LIMIT 5;
SELECT full_name FROM readers LIMIT 3;
```

**Заборонені операції (мають завершитися `permission denied`):**

```sql
SELECT email FROM readers;
SELECT * FROM borrowings;
SELECT * FROM books_log;
INSERT INTO authors (first_name, last_name) VALUES ('Тест','Тест');
```

![Тестування](../screenshots/05-roletest.png)

## Висновки та рекомендації

1. **Аналіз продуктивності запитів.** Виконано аналіз трьох запитів за допомогою `EXPLAIN (ANALYZE, BUFFERS)` на таблицях зі 100–200 тисячами рядків. Запити 1 і 3 до створення індексів використовували `Parallel Seq Scan` по `borrowings`.
2. **Індекси та результати.** Створено три індекси. Час виконання запиту 1 зменшився на **97.3 %** (з 29.985 до 0.805 мс), запиту 2 — на **99.4 %** (з 32.661 до 0.199 мс), запиту 3 — на **51.4 %** (з 27.122 до 13.193 мс). Найбільший виграш дали вибіркові умови (запити 1 і 2). Для запиту 3 умова повертає кілька відсотків таблиці з розкиданих по ній рядків, тому прискорення помірне (у 2.1 раза). Це показує, що ефективність індексу залежить від вибірковості умови.
3. **Представлення (VIEW).** Створено `v_book_catalog` (каталог книг з авторами, категоріями та рейтингом) і `v_active_loans` (активні видачі зі статусом прострочення). Вони спрощують складні запити, а `v_active_loans` не містить контактних даних читачів.
4. **Тригер.** Реалізовано тригер, який автоматично логує вставку й оновлення таблиці `books` у `books_log` разом зі старими та новими значеннями у форматі JSONB, користувачем і часом.
5. **Користувач з обмеженими правами.** Створено користувача `library_reader` із мінімально потрібними правами. Перевірка показала, що читання каталогу, представлень і стовпців `reader_id`, `full_name` дозволене, а читання `email`, таблиць `borrowings` і `books_log` та запис у таблиці відхиляються помилкою `permission denied`.

### Рекомендації

- Створювати індекси лише для запитів із високовибірковими умовами та перевіряти їх ефективність через `EXPLAIN ANALYZE`, а не покладатися на припущення.
- Пам'ятати, що кожен індекс уповільнює `INSERT`, `UPDATE` і `DELETE` та займає місце, тому надлишкові індекси варто видаляти.
- Для запитів по вузьких діапазонах `borrowed_at` (один день) індекс буде ефективнішим, а для часто повторюваних вибірок можна розглянути частковий індекс.
- Видавати користувачам мінімально потрібні права й доступ до даних надавати через представлення, не включаючи в них зайвих персональних стовпців.

### Труднощі

Перші виміри запитів після створення індексу показують аномально великий час через «холодний» кеш, тому всі запити виконувалися двічі, а для порівняння брався другий запуск.
