СУБД: PostgreSQL (Supabase), схема library.
Відношення
| Таблиця | Первинний ключ | Зовнішні ключі | Унікальність |
| :--- | :--- | :--- | :--- |
| `authors` (`author_id`, `first_name`, `last_name`, `birth_year`, `country`) | `author_id` | — | — |
| `publishers` (`publisher_id`, `name`, `city`) | `publisher_id` | — | `name` |
| `categories` (`category_id`, `name`) | `category_id` | — | `name` |
| `books` (`book_id`, `title`, `isbn`, `publish_year`, `pages`, `language`, `file_format`, `file_size_mb`, `publisher_id`, `category_id`) | `book_id` | `publisher_id` → `publishers`, `category_id` → `categories` | `isbn` |
| `book_authors` (`book_id`, `author_id`) | (`book_id`, `author_id`) | `book_id` → `books`, `author_id` → `authors` | складений PK |
| `readers` (`reader_id`, `full_name`, `email`, `registered_at`) | `reader_id` | — | `email` |
| `borrowings` (`borrowing_id`, `book_id`, `reader_id`, `borrowed_at`, `due_at`, `returned_at`) | `borrowing_id` | `book_id` → `books`, `reader_id` → `readers` | частковий унікальний індекс на `book_id` де `returned_at IS NULL` |
| `reviews` (`review_id`, `book_id`, `reader_id`, `rating`, `comment`, `created_at`) | `review_id` | `book_id` → `books`, `reader_id` → `readers` | (`book_id`, `reader_id`) |
Зв'язки

    books — authors: багато-до-багатьох через book_authors.

    categories — books: один-до-багатьох.

    publishers — books: один-до-багатьох.

    books — borrowings: один-до-багатьох.

    readers — borrowings: один-до-багатьох.

    books — reviews: один-до-багатьох.

    readers — reviews: один-до-багатьох.

Правила видалення

    ON DELETE RESTRICT: видавця, категорію або читача, на які є посилання, видалити не можна; книгу, яка має активні видачі, теж.

    ON DELETE CASCADE: при видаленні книги автоматично видаляються її рядки в book_authors і reviews; при видаленні читача — його відгуки.

Перевірка третьої нормальної форми

    1НФ. Усі атрибути атомарні. Автори не зберігаються списком у полі books, а винесені в окрему таблицю authors і зв'язок book_authors.

    2НФ. Єдина таблиця зі складеним ключем — book_authors, вона не має неключових атрибутів. В усіх інших таблицях ключ простий (SERIAL), тому часткових залежностей немає.

    3НФ. Транзитивних залежностей немає:

        дані про книгу (назва, ISBN, рік, сторінки) зберігаються лише в books, а borrowings і reviews посилаються на книгу через book_id;

        характеристики автора (ім'я, країна) зберігаються лише в authors;

        дані видавця й категорії зберігаються лише в publishers і categories;

        дані читача зберігаються лише в readers;

        поле reviews.rating не дублює жодних даних книги: це незалежна оцінка читача.

Обмеження цілісності

    CHECK на роки, кількість сторінок, формати файлів (PDF, EPUB, FB2, MOBI), розмір файлу, рейтинг (1–5), дати видачі.

    UNIQUE (book_id, reader_id) у reviews забороняє один читач — один відгук на книгу.

    Частковий унікальний індекс UNIQUE (book_id) WHERE returned_at IS NULL забороняє видати одну книгу двом читачам одночасно.

    Індекси створено на зовнішніх ключах і на borrowings.returned_at (для пошуку активних видач).
