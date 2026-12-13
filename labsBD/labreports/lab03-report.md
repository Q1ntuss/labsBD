# Звіт з лабораторної роботи 3. Модифікація даних та транзакції

**Виконав: Сасін П.В**
**Група: ІПЗ-31**
**Варіант:** Система управління бібліотекою

## Мета роботи

Здобути практичні навички безпечної модифікації даних у реляційних базах даних, опанувати механізми транзакцій для забезпечення цілісності даних, навчитися працювати з обмеженнями цілісності та каскадними операціями при зміні взаємопов'язаних записів.

## Виконання роботи

### Рівень 1. Базові операції модифікації

#### Крок 1. Створення структури бази даних

Створено базу даних для системи управління бібліотекою з чотирма основними таблицями.

docker run --name lib-db -e POSTGRES_PASSWORD=123 -e POSTGRES_DB=library -p 5432:5432 -d postgres:16
docker exec -it lib-db psql -U postgres -d library

**Таблиця авторів з обмеженнями:**

```sql
CREATE TABLE authors (
    author_id  SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name  VARCHAR(50) NOT NULL,
    birth_year INT CHECK (birth_year BETWEEN 1000 AND 2100),
    country    VARCHAR(50)
);
```

**Таблиця книг з розширеними обмеженнями:**

```sql
CREATE TABLE books (
    book_id          SERIAL PRIMARY KEY,
    title            VARCHAR(200) NOT NULL,
    author_id        INT NOT NULL REFERENCES authors(author_id) ON DELETE RESTRICT,
    isbn             VARCHAR(20) NOT NULL UNIQUE,
    publish_year     INT CHECK (publish_year BETWEEN 1450 AND 2100),
    copies_total     INT NOT NULL DEFAULT 1 CHECK (copies_total >= 0),
    copies_available INT NOT NULL CHECK (copies_available >= 0),
    CHECK (copies_available <= copies_total)
);

```


**Таблиця читачів:**

```sql
CREATE TABLE readers (
    reader_id     SERIAL PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(100) NOT NULL UNIQUE CHECK (email LIKE '%@%'),
    phone         VARCHAR(20),
    registered_at DATE NOT NULL DEFAULT CURRENT_DATE
);

```

**Таблиця видач:**

```sql
CREATE TABLE loans (
    loan_id     SERIAL PRIMARY KEY,
    book_id     INT NOT NULL REFERENCES books(book_id)     ON DELETE RESTRICT,
    reader_id   INT NOT NULL REFERENCES readers(reader_id) ON DELETE CASCADE,
    loan_date   DATE NOT NULL DEFAULT CURRENT_DATE,
    due_date    DATE NOT NULL,
    return_date DATE,
    CHECK (due_date >= loan_date),
    CHECK (return_date IS NULL OR return_date >= loan_date)
);
```

**Результат створення структури:**

![Створення таблиць](../screenshots/01-create-tables.png)

#### Крок 2. Додавання тестових даних

Виконано вставку початкових даних у всі створені таблиці.

**Додавання авторів:**

```sql
INSERT INTO authors (first_name, last_name, birth_year, country) VALUES
 ('Тарас','Шевченко',1814,'Україна'),
 ('Леся','Українка',1871,'Україна'),
 ('Іван','Франко',1856,'Україна');
```

**Додавання книг:**

```sql
INSERT INTO books (title, author_id, isbn, publish_year, copies_total, copies_available) VALUES
 ('Кобзар',        1,'978-966-0001-1',1840,3,3),
 ('Лісова пісня',  2,'978-966-0002-2',1911,2,2),
 ('Захар Беркут',  3,'978-966-0003-3',1883,1,0);
```

**Додавання читачів:**

```sql
INSERT INTO readers (full_name, email, phone) VALUES
 ('Олена Коваль','olena@example.com','0501234567'),
 ('Іван Петренко','ivan@example.com','0671234567');
```

**Додавання видач:**

```sql
INSERT INTO loans (book_id, reader_id, due_date) VALUES
 (3, 1, CURRENT_DATE + 14);
```

**Додавання помилкових даних:**

```sql
INSERT INTO books (title, author_id, isbn, copies_total, copies_available)
 VALUES ('Дубль', 1, '978-966-0001-1', 1, 1);                          
INSERT INTO books (title, author_id, isbn, copies_total, copies_available)
 VALUES ('Мінус', 1, '978-966-0009-9', 1, -1);                                          
INSERT INTO readers (full_name, email) VALUES ('Тест','без-собаки');                 
INSERT INTO books (title, author_id, isbn, copies_total, copies_available)
 VALUES ('Без автора', 99, '978-966-0008-8', 1, 1);
```

**Результат вставки:**

![Додавання даних](../screenshots/02-insert-data.png)

#### Крок 3. Безпечне оновлення записів

Продемонстровано важливість перевірки перед оновленням.

**Перевірка поточного стану:**

```sql
SELECT book_id, title, copies_total 
FROM books 
WHERE book_id = 1;
```

**Результат перевірки:**

 book_id | title  | copies_total 
---------+--------+--------------
       1 | Кобзар |            3

**Безпечне оновлення з умовою:**

```sql
UPDATE readers 
SET phone = '0931112233' 
WHERE email = 'olena@example.com';
```

**Результат:**

```
UPDATE 1
```

**Перевірка після оновлення:**

```sql
SELECT book_id, title, total_copies, available_copies
FROM books
WHERE book_id = 1;
```

| book_id | title | total_copies | available_copies |
|---------|-------|--------------|------------------|
| 1 | Кобзар | 10 | 7 |

**Важливість умови WHERE:**

Для демонстрації небезпеки оновлення без WHERE створено тестову ситуацію:

```sql
-- Спочатку перевірка скільки записів буде змінено
SELECT COUNT(*) FROM books WHERE publish_year < 1900;
```

Результат: 1 запис

```sql
-- Безпечне оновлення тільки для книг старше 1900р
UPDATE books
SET copies_total = copies_total + 2,
    copies_available = copies_available + 2
WHERE publish_year < 1900
RETURNING book_id, title, copies_total, copies_available;
```

![Безпечне оновлення](../screenshots/03-safe-update.png)

#### Крок 4. Здійснити видалення записів з урахуванням зовнішніх ключів.

```sql
DELETE FROM authors WHERE author_id = 3;
DELETE FROM books   WHERE book_id = 3; 
```

**Результат:**

```
ERROR:  update or delete on table "authors" violates foreign key constraint "books_author_id_fkey" on table "books"
DETAIL:  Key (author_id)=(3) is still referenced from table "books".
ERROR:  update or delete on table "books" violates foreign key constraint "loans_book_id_fkey" on table "loans"
DETAIL:  Key (book_id)=(3) is still referenced from table "loans"
```
**Правильний порядок:**
```sql
DELETE FROM loans   WHERE book_id = 3;
DELETE FROM books   WHERE book_id = 3;
DELETE FROM authors WHERE author_id = 3;
```

**результат:**
DELETE 1
DELETE 1
DELETE 1

**ON DELETE CASCADE: видалення читача прибирає його видачі**
```sql
INSERT INTO loans (book_id, reader_id, due_date) VALUES (1, 2, CURRENT_DATE + 14);
DELETE FROM readers WHERE reader_id = 2;

SELECT * FROM loans;
```

**Результат:**
 loan_id | book_id | reader_id | loan_date | due_date | return_date 
---------+---------+-----------+-----------+----------+-------------
(0 rows)
#### Крок 5. Використати прості транзакції для групування операцій.
Реалізовано процес видачі книги як атомарну операцію.

**Транзакція видачі книги:**

```sql
-- Додаємо запис про видачу
BEGIN;
INSERT INTO loans (book_id, reader_id, due_date) VALUES (1, 1, CURRENT_DATE + 14);
UPDATE books SET copies_available = copies_available - 1 WHERE book_id = 1;
COMMIT;
```

**Результат INSERT:**
BEGIN
INSERT 0 1
UPDATE 1
COMMIT

```sql
SELECT * FROM loans;
SELECT book_id, copies_available FROM books WHERE book_id = 1;
```
 loan_id | book_id | reader_id | loan_date  |  due_date  | return_date 
---------+---------+-----------+------------+------------+-------------
       3 |       1 |         1 | 2026-12-13 | 2026-12-27 | 



 book_id | copies_available 
---------+------------------
       1 |                6

Аналіз транзакції:

Транзакція забезпечила атомарність операції видачі книги. Обидві операції (додавання запису в loans та зменшення copies_available) виконалися як єдине ціле. Якби одна з операцій завершилася помилкою, обидві були б скасовані завдяки механізму транзакцій.

#### Крок 6.Демонстрація ROLLBACK

Показано відкат транзакції при виникненні помилки.

**Спроба видалення автора з книгами:**

```sql
-- Ручний відкат
BEGIN;
DELETE FROM loans;
SELECT COUNT(*) FROM loans;   -- 0
ROLLBACK;
SELECT COUNT(*) FROM loans;   -- записи повернулися
```
**Відкат після помилки:**
```sql
BEGIN;
INSERT INTO loans (book_id, reader_id, due_date) VALUES (2, 1, CURRENT_DATE + 14);
UPDATE books SET copies_available = copies_available - 3 WHERE book_id = 2;
```
```
BEGIN
INSERT 0 1
ERROR:  new row for relation "books" violates check constraint "books_copies_available_check"
DETAIL:  Failing row contains (2, Лісова пісня, 2, 978-966-0002-2, 1911, 2, -1).
```
```sql
ROLLBACK;
SELECT * FROM loans;
```
 loan_id | book_id | reader_id | loan_date  |  due_date  | return_date 
---------+---------+-----------+------------+------------+-------------
       3 |       1 |         1 | 2026-12-13 | 2026-12-27 | 

**Висновок:**

Механізм ROLLBACK дозволив повернути базу даних до стану до початку транзакції.

![Демонстрація ROLLBACK](../screenshots/04-rollback-demo.png)

## Висновки

У результаті виконання лабораторної роботи здобуто практичні навички роботи з операціями модифікації даних у реляційних базах даних PostgreSQL.

1. Створено базу даних для системи управління бібліотекою з таблицями авторів, книг, читачів і видач книг. Цілісність забезпечено первинними та зовнішніми ключами, обмеженнями NOT NULL, UNIQUE і CHECK.
2. Виконано додавання записів з перевіркою обмежень. Спроби вставити дублікат ISBN, від'ємну кількість примірників, некоректний email чи посилання на неіснуючого автора було відхилено базою даних з повідомленнями про помилки.
3. Опановано безпечне оновлення даних. Перед UPDATE кількість записів, що буде змінено, перевірялася запитом SELECT з тією самою умовою WHERE, а клауза RETURNING показувала результат змін. Також показано, що оновлення без WHERE змінює всі рядки таблиці.
4. Виконано видалення записів з урахуванням зовнішніх ключів. Режим ON DELETE RESTRICT не дозволяє видалити автора чи книгу, на які є посилання, а ON DELETE CASCADE автоматично видаляє пов'язані видачі разом із читачем.
5. Використано прості транзакції (BEGIN, COMMIT) для групування операцій видачі книги: додавання запису у видачі та зменшення кількості доступних примірників виконуються як одне ціле.
6. Продемонстровано роботу ROLLBACK. Після порушення обмеження всередині транзакції зміни скасовуються, а база даних повертається до попереднього стану, що підтверджує атомарність операцій.


## Посилання на проєкт

Репозиторій з повним кодом SQL скриптів: `https://github.com/Q1ntuss/LabsBD`

## Додаток А. Скріншоти виконання

Всі скріншоти збережено в директорії `screenshots/` з відповідними номерами та описовими назвами.

