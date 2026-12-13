import psycopg2

DSN = "postgresql://postgres.lwqvqxdjnwkwfabeaxci:L3AF3ater234561@aws-1-eu-west-2.pooler.supabase.com:5432/postgres?sslmode=require"

conn = psycopg2.connect(DSN)


def execute(sql, params=(), fetch=False):
    """Виконує запит; при помилці робить ROLLBACK і повертає None."""
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() if fetch else None
        conn.commit()
        return rows
    except psycopg2.Error as e:
        conn.rollback()
        print(f"Помилка БД: {(e.pgerror or str(e)).strip()}")
        return None


def read_int(prompt):
    try:
        return int(input(prompt))
    except ValueError:
        print("Потрібно ввести ціле число.")
        return None


# ---------- КНИГИ ----------
def list_books():
    rows = execute("""
        SELECT b.book_id, b.title,
               string_agg(a.first_name || ' ' || a.last_name, ', '),
               b.publish_year, c.name
        FROM books b
        JOIN book_authors ba ON ba.book_id = b.book_id
        JOIN authors a ON a.author_id = ba.author_id
        JOIN categories c ON c.category_id = b.category_id
        GROUP BY b.book_id, c.name
        ORDER BY b.book_id""", fetch=True)
    for r in rows or []:
        print(f"#{r[0]:<3} {r[1]} | {r[2]} | {r[3]} | {r[4]}")


def search_books():
    q = input("Частина назви: ").strip()
    rows = execute("SELECT book_id, title, publish_year FROM books "
                   "WHERE title ILIKE %s ORDER BY title", (f"%{q}%",), fetch=True)
    for r in rows or []:
        print(f"#{r[0]:<3} {r[1]} ({r[2]})")
    if rows == []:
        print("Нічого не знайдено.")


def add_book():
    title = input("Назва: ").strip()
    isbn = input("ISBN: ").strip()
    fmt = input("Формат (PDF/EPUB/FB2/MOBI): ").strip().upper()
    year = read_int("Рік видання: ")
    pages = read_int("Кількість сторінок: ")
    pub = read_int("ID видавця: ")
    cat = read_int("ID категорії: ")
    aut = read_int("ID автора: ")
    if None in (year, pages, pub, cat, aut):
        return
    try:
        with conn.cursor() as cur:   # дві вставки в одній транзакції
            cur.execute("""INSERT INTO books
                (title, isbn, publish_year, pages, file_format, publisher_id, category_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING book_id""",
                (title, isbn, year, pages, fmt, pub, cat))
            book_id = cur.fetchone()[0]
            cur.execute("INSERT INTO book_authors (book_id, author_id) VALUES (%s,%s)",
                        (book_id, aut))
        conn.commit()
        print(f"Книгу додано, ID = {book_id}")
    except psycopg2.Error as e:
        conn.rollback()
        print(f"Помилка БД: {(e.pgerror or str(e)).strip()}")


def update_book():
    book_id = read_int("ID книги: ")
    if book_id is None:
        return
    title = input("Нова назва (Enter - без змін): ").strip() or None
    year_s = input("Новий рік (Enter - без змін): ").strip()
    year = int(year_s) if year_s.isdigit() else None
    rows = execute("""UPDATE books SET title = COALESCE(%s, title),
                      publish_year = COALESCE(%s, publish_year)
                      WHERE book_id = %s RETURNING title""",
                   (title, year, book_id), fetch=True)
    if rows is not None:
        print(f"Оновлено: {rows[0][0]}" if rows else "Книгу не знайдено.")


def delete_book():
    book_id = read_int("ID книги: ")
    if book_id is None:
        return
    rows = execute("DELETE FROM books WHERE book_id = %s RETURNING title",
                   (book_id,), fetch=True)
    if rows is not None:
        print(f"Видалено: {rows[0][0]}" if rows else "Книгу не знайдено.")


# ---------- ЧИТАЧІ ----------
def list_readers():
    for r in execute("SELECT reader_id, full_name, email FROM readers ORDER BY reader_id",
                     fetch=True) or []:
        print(f"#{r[0]:<3} {r[1]} | {r[2]}")


def add_reader():
    name = input("ПІБ: ").strip()
    email = input("Email: ").strip()
    rows = execute("INSERT INTO readers (full_name, email) VALUES (%s,%s) RETURNING reader_id",
                   (name, email), fetch=True)
    if rows:
        print(f"Читача додано, ID = {rows[0][0]}")


def delete_reader():
    rid = read_int("ID читача: ")
    if rid is None:
        return
    rows = execute("DELETE FROM readers WHERE reader_id = %s RETURNING full_name",
                   (rid,), fetch=True)
    if rows is not None:
        print(f"Видалено: {rows[0][0]}" if rows else "Читача не знайдено.")


MENU = {
    "1": ("Список книг", list_books), "2": ("Пошук книги", search_books),
    "3": ("Додати книгу", add_book), "4": ("Змінити книгу", update_book),
    "5": ("Видалити книгу", delete_book), "6": ("Список читачів", list_readers),
    "7": ("Додати читача", add_reader), "8": ("Видалити читача", delete_reader),
}

if __name__ == "__main__":
    while True:
        print("\n=== Електронна бібліотека ===")
        for k, (label, _) in MENU.items():
            print(f"{k}. {label}")
        print("0. Вихід")
        choice = input("Ваш вибір: ").strip()
        if choice == "0":
            break
        action = MENU.get(choice)
        action[1]() if action else print("Невірний пункт меню.")
    conn.close()
