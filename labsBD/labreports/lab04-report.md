# Звіт з лабораторної роботи №4

## Загальна інформація

- **ПІБ студента:** Сасін П.В
- **Група:** ІПЗ-31
- **Варіант (предметна область):** Електронна бібліотека
- **Рівень виконання:** 1 (самооцінка: 3, «задовільно»)
- **Репозиторій:** https://github.com/Q1ntuss/labsBD

## Опис предметної області

Електронна бібліотека зберігає книги в кількох форматах (PDF, EPUB, FB2, MOBI). Кожна книга має назву, рік випуску, кількість сторінок, мову, видавця та одного або кількох авторів. Кожна книга належить до однієї категорії (жанру). Читачі можуть брати книги на певний термін: видача прив'язана до книги, читача, дати видачі та дати повернення. Крім того, читачі можуть залишати відгуки та оцінки на книги.

Система має підтримувати такі операції:

- ведення довідників книг, авторів, категорій, видавців і читачів;
- облік видачі книг без дублювання активних видач (одна й та сама книга не може бути видана двом читачам одночасно);
- звіти: список усіх книг з авторами, видавцями та категоріями; категорії за кількістю книг; книги з оцінкою вище середньої; рейтинг читачів за кількістю видач.

## Концептуальна модель
Модель містить 8 сутностей: Книга (books), Автор (authors), Категорія (categories), Видавець (publishers), Читач (readers), Видача (borrowings), Відгук (reviews) та асоціативну сутність book_authors для зв'язку «багато-до-багатьох» між книгами й авторами.

Зв'язки:

- книга має багато авторів, автор належить багатьом книгам (M:N) — через book_authors;
- книга належить до однієї категорії (1:N) — categories → books;
- книга видана одним видавцем (1:N) — publishers → books;
- книга має багато видач (1:N) — books → borrowings;
- читач має багато видач (1:N) — readers → borrowings;
- книга має багато відгуків (1:N) — books → reviews;
- читач залишає багато відгуків (1:N) — readers → reviews.

Обмеження цілісності (для фізичної реалізації):
- borrowings має UNIQUE(book_id) для активних видач (частковий індекс WHERE returned_at IS NULL), щоб одна книга не була видана двом читачам одночасно;
- reviews має UNIQUE(book_id, reader_id), щоб один читач міг залишити лише один відгук на книгу;
- books.isbn — UNIQUE;
- readers.email — UNIQUE.


Код діаграми (Mermaid) лежить у файлі `docs/er_diagram.md`.

![ER-діаграма](../assets/er_diagram.png)

## Логічна схема

Опис таблиць, ключів, правил видалення та перевірку 3НФ винесено в файл [logical_schema.md](logical_schema.md). Коротко:

- усі таблиці мають сурогатний первинний ключ SERIAL, крім book_authors, де ключ складений;
- таблиця book_authors усуває повторювані групи (автори не зберігаються списком у полі);
- характеристики книги, автора, видавця, категорії та читача зберігаються в окремих таблицях, транзитивних залежностей немає, тому схема відповідає третій нормальній формі.

## Реалізація в PostgreSQL

Скрипт database/01_create_tables.sql створює схему library та 8 таблиць: authors, publishers, categories, books, book_authors, readers, borrowings, reviews. Для кожної таблиці визначено обмеження цілісності: PRIMARY KEY (унікальність записів), FOREIGN KEY (зв’язки між таблицями), UNIQUE (наприклад, для ISBN та email), NOT NULL (обов’язкові поля) та CHECK (наприклад, рік видання > 0, кількість сторінок > 0). Додатково створено індекси для зовнішніх ключів та полів, що часто використовуються в пошуку.

```sql
CREATE TABLE authors (
    author_id  SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name  VARCHAR(50) NOT NULL,
    birth_year INT CHECK (birth_year BETWEEN 1000 AND 2100),
    country    VARCHAR(50) NOT NULL DEFAULT 'Україна'
);

CREATE TABLE publishers (
    publisher_id SERIAL PRIMARY KEY,
    name         VARCHAR(100) NOT NULL UNIQUE,
    city         VARCHAR(50)
);

CREATE TABLE categories (
    category_id SERIAL PRIMARY KEY,
    name        VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE books (
    book_id      SERIAL PRIMARY KEY,
    title        VARCHAR(200) NOT NULL,
    isbn         VARCHAR(20)  NOT NULL UNIQUE,
    publish_year INT CHECK (publish_year BETWEEN 1450 AND 2100),
    pages        INT CHECK (pages > 0),
    language     VARCHAR(30)  NOT NULL DEFAULT 'українська',
    file_format  VARCHAR(10)  NOT NULL CHECK (file_format IN ('PDF','EPUB','FB2','MOBI')),
    file_size_mb NUMERIC(6,2) CHECK (file_size_mb > 0),
    publisher_id INT NOT NULL REFERENCES publishers(publisher_id) ON DELETE RESTRICT,
    category_id  INT NOT NULL REFERENCES categories(category_id)  ON DELETE RESTRICT
);

CREATE TABLE book_authors (
    book_id   INT NOT NULL REFERENCES books(book_id)     ON DELETE CASCADE,
    author_id INT NOT NULL REFERENCES authors(author_id) ON DELETE RESTRICT,
    PRIMARY KEY (book_id, author_id)
);

CREATE TABLE readers (
    reader_id     SERIAL PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(100) NOT NULL UNIQUE CHECK (email LIKE '%_@_%'),
    registered_at DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE borrowings (
    borrowing_id SERIAL PRIMARY KEY,
    book_id      INT  NOT NULL REFERENCES books(book_id)     ON DELETE RESTRICT,
    reader_id    INT  NOT NULL REFERENCES readers(reader_id) ON DELETE RESTRICT,
    borrowed_at  DATE NOT NULL DEFAULT CURRENT_DATE,
    due_at       DATE NOT NULL,
    returned_at  DATE,
    CHECK (due_at >= borrowed_at),
    CHECK (returned_at IS NULL OR returned_at >= borrowed_at)
);

CREATE TABLE reviews (
    review_id  SERIAL PRIMARY KEY,
    book_id    INT NOT NULL REFERENCES books(book_id)     ON DELETE CASCADE,
    reader_id  INT NOT NULL REFERENCES readers(reader_id) ON DELETE CASCADE,
    rating     SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment    TEXT,
    created_at DATE NOT NULL DEFAULT CURRENT_DATE,
    UNIQUE (book_id, reader_id)
);

CREATE INDEX idx_books_category   ON books(category_id);
CREATE INDEX idx_borrowings_book  ON borrowings(book_id);
CREATE INDEX idx_borrowings_reader ON borrowings(reader_id);
CREATE UNIQUE INDEX idx_borrowings_active_book ON borrowings (book_id) WHERE returned_at IS NULL;
```

Особливості:

- `ON DELETE RESTRICT` захищає від видалення видавців, категорій, авторів, книг і читачів, на які є посилання;

- `ON DELETE CASCADE` прибирає зв'язки книга-автор і відгуки разом із батьківським записом;

- `UNIQUE (book_id, reader_id)` у reviews не дозволяє одному читачу залишити більше одного відгуку на книгу;

- частковий унікальний індекс idx_borrowings_active_book не дозволяє видати одну книгу двом читачам одночасно (активною вважається видача, де returned_at IS NULL).

**Результат виконання скрипту:**

![Створення таблиць](../screenshots/04-createdb.png)

### Тестові дані

Скрипт `database/02_insert_data.sql` додає не менше 10 записів у кожну таблицю (книг, зв'язків книга-автор і видач — по 11): 
```sql
INSERT INTO authors (first_name, last_name, birth_year) VALUES
 ('Тарас','Шевченко',1814),('Леся','Українка',1871),('Іван','Франко',1856),
 ('Михайло','Коцюбинський',1864),('Ліна','Костенко',1930),('Василь','Стус',1938),
 ('Оксана','Забужко',1960),('Сергій','Жадан',1974),('Юрій','Андрухович',1960),
 ('Ольга','Кобилянська',1863);

INSERT INTO publishers (name, city) VALUES
 ('А-БА-БА-ГА-ЛА-МА-ГА','Київ'),('Видавництво Старого Лева','Львів'),('Фоліо','Харків'),
 ('Ранок','Харків'),('Богдан','Тернопіль'),('Каменяр','Львів'),('Дніпро','Київ'),
 ('Темпора','Київ'),('Критика','Київ'),('Либідь','Київ');

INSERT INTO categories (name) VALUES
 ('Поезія'),('Проза'),('Драма'),('Історія'),('Наука'),('Дитяча література'),
 ('Філософія'),('Публіцистика'),('Класика'),('Сучасна проза');

INSERT INTO books (title, isbn, publish_year, pages, file_format, file_size_mb, publisher_id, category_id) VALUES
 ('Кобзар','978-966-0001-01',1840,704,'PDF',8.50,1,1),
 ('Лісова пісня','978-966-0002-02',1911,120,'EPUB',1.20,2,3),
 ('Захар Беркут','978-966-0003-03',1883,256,'PDF',3.10,3,2),
 ('Тіні забутих предків','978-966-0004-04',1911,160,'EPUB',1.80,4,9),
 ('Маруся Чурай','978-966-0005-05',1979,192,'FB2',0.90,5,1),
 ('Палімпсест','978-966-0006-06',1986,320,'PDF',4.20,6,1),
 ('Інтернат','978-966-0008-08',2017,288,'EPUB',2.40,8,10),
 ('Рекреації','978-966-0009-09',1992,160,'FB2',1.10,9,10),
 ('Земля','978-966-0010-10',1902,208,'PDF',2.70,10,2),
 ('Intermezzo','978-966-0011-11',1909,96,'EPUB',0.80,1,9),
 ('Мойсей','978-966-0012-12',1905,160,'PDF',1.60,3,1);

INSERT INTO book_authors (book_id, author_id) VALUES
 (1,1),(2,2),(3,3),(4,4),(5,5),(6,6),(7,8),(8,9),(9,10),(10,4),(11,3);

INSERT INTO readers (full_name, email, registered_at) VALUES
 ('Олена Коваль','olena.koval@example.com','2026-01-15'),
 ('Іван Петренко','ivan.petrenko@example.com','2026-02-03'),
 ('Марія Шевчук','maria.shevchuk@example.com','2026-02-20'),
 ('Андрій Бондар','andriy.bondar@example.com','2026-03-11'),
 ('Софія Мельник','sofia.melnyk@example.com','2026-04-02'),
 ('Дмитро Ткачук','dmytro.tkachuk@example.com','2026-04-18'),
 ('Наталія Кравець','nataliya.kravets@example.com','2026-05-09'),
 ('Максим Лисенко','maksym.lysenko@example.com','2026-06-01'),
 ('Ірина Гончар','iryna.honchar@example.com','2026-07-14'),
 ('Тарас Савчук','taras.savchuk@example.com','2026-08-22');

INSERT INTO borrowings (book_id, reader_id, borrowed_at, due_at, returned_at) VALUES
 (1,1,'2026-09-01','2026-09-15','2026-09-12'),
 (2,1,'2026-09-20','2026-10-04','2026-10-01'),
 (3,2,'2026-09-05','2026-09-19','2026-09-18'),
 (1,3,'2026-10-02','2026-10-16','2026-10-20'),
 (4,4,'2026-10-10','2026-10-24',NULL),
 (5,5,'2026-10-15','2026-10-29','2026-10-27'),
 (6,2,'2026-11-01','2026-11-15',NULL),
 (7,7,'2026-11-10','2026-11-24','2026-11-22'),
 (2,8,'2026-11-18','2026-12-02',NULL),
 (1,9,'2026-12-01','2026-12-15',NULL),
 (3,10,'2026-12-05','2026-12-19',NULL);

INSERT INTO reviews (book_id, reader_id, rating, comment) VALUES
 (1,1,5,'Класика, яку варто перечитувати'),(1,3,4,'Зручний формат'),
 (2,1,5,'Чудова драма'),(3,2,4,'Цікавий сюжет'),(4,4,5,'Атмосферно'),
 (5,5,5,'Дуже глибока поезія'),(6,2,4,'Складна, але сильна'),
 (7,7,5,'Актуальна проза'),(2,8,4,'Гарне видання'),(9,3,4,'Корисне видання');
 
```
Завершальний запит скрипту показує кількість рядків у кожній таблиці:
```sql
SELECT 'authors' t, COUNT(*) FROM authors UNION ALL SELECT 'publishers', COUNT(*) FROM publishers
UNION ALL SELECT 'categories', COUNT(*) FROM categories UNION ALL SELECT 'books', COUNT(*) FROM books
UNION ALL SELECT 'book_authors', COUNT(*) FROM book_authors UNION ALL SELECT 'readers', COUNT(*) FROM readers
UNION ALL SELECT 'borrowings', COUNT(*) FROM borrowings UNION ALL SELECT 'reviews', COUNT(*) FROM reviews;
```
Очікуваний результат: authors — 10, publishers — 10, categories — 10, books — 11, book_authors — 11, readers — 10, borrowings — 11, reviews — 10.

![Кількість записів](../screenshots/04-fillTable.png)

## Налаштування Docker

Docker у цій роботі не використовувався. Базу даних PostgreSQL розгорнуто в хмарному сервісі Supabase (проєкт `lab`), скрипти виконувалися через SQL Editor. Усі об'єкти створено в окремій схемі `library`, щоб не змішувати їх із таблицями інших лабораторних робіт. Скрипти з папки `database/` самодостатні й за потреби можуть бути виконані в контейнері PostgreSQL.

## SQL-запити

Усі запити лежать у файлі `assets/queries.sql`.

### Запит 1. Проста вибірка з фільтрацією та сортуванням

```sql
-- 1. Простий: книги після 1950 року
SELECT title, publish_year FROM books WHERE publish_year > 1950 ORDER BY publish_year;
```

Результат: 4 рядки — «Маруся Чурай» (1979), «Палімпсест» (1986), «Рекреації» (1992) та «Інтернат» (2017). Книги відсортовано за роком видання за зростанням.

![Запит 1](../screenshots/04-q1.png)

### Запит 2. З'єднання таблиць (JOIN)


```sql
-- 2. JOIN з агрегацією рядків: книги з авторами, видавцем і категорією
SELECT b.title,
       string_agg(a.first_name || ' ' || a.last_name, ', ') AS authors,
       p.name AS publisher, c.name AS category
FROM books b
JOIN book_authors ba ON ba.book_id = b.book_id
JOIN authors a       ON a.author_id = ba.author_id
JOIN publishers p    ON p.publisher_id = b.publisher_id
JOIN categories c    ON c.category_id = b.category_id
GROUP BY b.book_id, p.name, c.name
ORDER BY b.title;
```

Результат: 11 рядків — по одному на кожну книгу, з авторами, видавцем і категорією, відсортовано за назвою.

![Запит 2](../screenshots/04-q2.png)

### Запит 3.GROUP BY + HAVING

```sql
-- 3. GROUP BY + HAVING: категорії, де щонайменше 2 книги
SELECT c.name, COUNT(b.book_id) AS books_count
FROM categories c LEFT JOIN books b ON b.category_id = c.category_id
GROUP BY c.name
HAVING COUNT(b.book_id) >= 2
ORDER BY books_count DESC;
```

Результат: 4 категорії мають щонайменше 2 книги: «Поезія» — 4 книги, а «Проза», «Класика» і «Сучасна проза» — по 2 книги. Категорії з однією книгою або без книг відфільтровано умовою HAVING.

![Запит 3](../screenshots/04-q3.png)

### Запит 4. Підзапит

```sql
-- 4. Підзапит: книги з середньою оцінкою вище загальної середньої
SELECT b.title, ROUND(AVG(rv.rating), 2) AS avg_rating
FROM books b JOIN reviews rv ON rv.book_id = b.book_id
GROUP BY b.book_id, b.title
HAVING AVG(rv.rating) > (SELECT AVG(rating) FROM reviews)
ORDER BY avg_rating DESC;
```

Результат: загальна середня оцінка всіх відгуків дорівнює 4.5. Вище за неї мають три книги з оцінкою 5.0: «Тіні забутих предків», «Маруся Чурай» та «Інтернат». «Кобзар» і «Лісова пісня» мають середню 4.5, тому умовою «вище за середню» не проходять.

![Запит 4](../screenshots/04-q4.png)

### Запит 5. CTE та віконна функція

```sql
-- 5. CTE + віконна функція: рейтинг читачів за кількістю видач
WITH reader_stats AS (
    SELECT r.reader_id, r.full_name, COUNT(br.borrowing_id) AS loans_count
    FROM readers r LEFT JOIN borrowings br ON br.reader_id = r.reader_id
    GROUP BY r.reader_id, r.full_name
)
SELECT full_name, loans_count, RANK() OVER (ORDER BY loans_count DESC) AS place
FROM reader_stats ORDER BY place, full_name;
```

Результат: 10 читачів. Найбільше видач (по 2) мають Іван Петренко й Олена Коваль (спільне 1 місце), ще семеро читачів мають по 1 видачі (3 місце), а Дмитро Ткачук не має жодної (10 місце). Спільні місця показують особливість RANK(): після двох рівних перших місць наступне — третє.

![Запит 5](../screenshots/04-q5.png)

## Консольний застосунок

Застосунок реалізовано мовою Python з використанням бібліотеки psycopg2 для роботи з PostgreSQL. Код знаходиться у файлі console_app/main.py. Підключення до бази даних налаштовано через змінну середовища DATABASE_URL — це дозволяє не зберігати пароль у вихідному коді. Усі SQL-запити параметризовані (%s), що захищає від SQL-ін'єкцій. Після встановлення з'єднання виконується команда SET search_path TO library, щоб працювати з таблицями у відповідній схемі.

**Перегляд книг (Read)**

Застосунок успішно підключився до бази даних та вивів список книг разом з авторами та категоріями. Запит використовує JOIN для об'єднання таблиць books, book_authors, authors та categories.

![Перегляд книг](../screenshots/04-app1.png)

**Додавання книги (Create)**

Додано тестову книгу. Програма повернула її ID, що підтверджує успішну вставку запису. Вставка виконується в транзакції: спочатку створюється запис у books, потім — у book_authors.

![Додавання книги](../screenshots/04-addbook.png)

**Оновлення книги (Update)**

Змінено назву та рік видання доданої книги. Оновлення виконано з умовою WHERE, щоб змінити лише один запис. Використано COALESCE, щоб залишити поля без змін, якщо користувач нічого не ввів.

![Оновлення книги](../screenshots/04-update.png)

**Пошук за назвою**

Реалізовано пошук за частиною назви без урахування регістру (ILIKE). Запит повертає всі книги, що містять введений фрагмент.

![Пошук за назвою](../screenshots/04-search.png)

**Видалення книги (Delete)**

Тестову книгу видалено після підтвердження. Якщо книга має пов'язані записи в book_authors або borrowings, видалення блокується обмеженням ON DELETE RESTRICT, і застосунок виводить повідомлення про помилку.

![Видалення книги](../screenshots/04-delete.png)

## Висновки

У ході роботи пройдено повний цикл розробки бази даних: від аналізу предметної області до застосунку. Для електронної бібліотеки спроєктовано ER-модель із 8 сутностей, зв'язок «багато-до-багатьох» між книгами та авторами розв'язано через проміжну таблицю `book_authors`, а схему приведено до третьої нормальної форми. Структуру реалізовано в PostgreSQL з обмеженнями цілісності (`PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK`) та індексами, а базу наповнено тестовими даними (не менше 10 рядків у кожній таблиці). Написано 5 SQL-запитів різної складності (фільтрація, JOIN з `STRING_AGG`, групування з `HAVING`, підзапит, CTE з віконною функцією `RANK()`) і консольний застосунок на Python з операціями CRUD та пошуком.

Здобуто навички проєктування нормалізованої схеми, застосування обмежень для захисту даних (зокрема унікальність ISBN і email, один відгук читача на книгу та частковий індекс, що не дозволяє видати одну книгу двом читачам одночасно) та підключення застосунку до бази через `psycopg2` з параметризованими запитами.

Труднощі: потрібно було підібрати правильний рядок підключення (Session pooler), щоб застосунок на Fedora міг з'єднатися з базою; також довелося оновити версію `psycopg2-binary` під новішу версію Python.
