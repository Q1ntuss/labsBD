```mermaid
    erDiagram
  AUTHORS ||--o{ BOOK_AUTHORS : "пише"
  BOOKS ||--o{ BOOK_AUTHORS : "має авторів"
  PUBLISHERS ||--o{ BOOKS : "видає"
  CATEGORIES ||--o{ BOOKS : "класифікує"
  READERS ||--o{ BORROWINGS : "бере"
  BOOKS ||--o{ BORROWINGS : "видається"
  READERS ||--o{ REVIEWS : "пише"
  BOOKS ||--o{ REVIEWS : "отримує"
```
