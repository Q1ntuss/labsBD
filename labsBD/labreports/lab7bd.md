# Звіт з лабораторної роботи №7

## Загальна інформація

- **ПІБ студента:** Сасін П.В
- **Група:** ІПЗ-31
- **Тема:** Блог-система на MongoDB з вебінтерфейсом
- **Рівень виконання:** 1 (самооцінка: 3, «задовільно»)
- **Репозиторій:** https://github.com/Q1ntuss/labsBD

## Середовище

- MongoDB 8.0 у контейнері Podman (Fedora), база даних `blog_system`;
- `mongosh` для виконання скриптів (запускаються командою `podman exec mongo mongosh --quiet /blog_scripts/<файл>.js`);
- Node.js, Express і драйвер `mongodb` для вебсервера;
- HTML + JavaScript для клієнтського інтерфейсу.

## 1. Проєктування схеми документів

Схему спроєктовано під основні сценарії блогу: відображення списку постів і відкриття одного поста разом із коментарями. Тому застосовано гібридну модель.

- Коментарі вбудовані в пост (зв'язок «один до кількох»): вони завжди читаються разом із постом, а їх кількість обмежена, тож для відображення поста не потрібен додатковий запит чи `$lookup`.
- Автор і категорія зберігаються посиланнями (`author_id`, `category_id`), бо ці дані спільні для багатьох постів, і їх зміна не вимагає оновлення кожного поста.
- Лічильники (`metadata.views`, `metadata.likes`, `metadata.reading_time_min`) зберігаються в документі поста, щоб не рахувати їх щоразу агрегацією.
- Теги зберігаються масивом рядків у пості та категорії.

Недолік такого підходу: щоб показати ім'я автора чи назву категорії, потрібен додатковий запит або `$lookup` (його використано в агрегаціях розділу 5).

### Колекція `users`

| Поле | Тип | Обмеження |
| :--- | :--- | :--- |
| `_id` | ObjectId | первинний ключ |
| `username` | string | 3-30 символів |
| `email` | string | формат email, унікальне (індекс) |
| `display_name` | string | відображуване ім'я, не менше 2 символів |
| `role` | string | `author`, `reader`, `admin` |
| `created_at` | date | обов'язкове |

### Колекція `posts`

| Поле | Тип | Обмеження |
| :--- | :--- | :--- |
| `_id` | ObjectId | первинний ключ |
| `title` | string | 5-200 символів |
| `slug` | string | унікальний (індекс), шаблон `^[a-z0-9-]+$` |
| `author_id` | ObjectId | посилання на `users._id` |
| `category_id` | ObjectId | посилання на `categories._id` |
| `tags` | array of string | теги поста |
| `content` | string | не менше 20 символів |
| `status` | string | `draft`, `published` |
| `created_at` | date | обов'язкове |
| `metadata` | object | `views`, `likes`, `reading_time_min` (числа, `views` і `likes` не менше 0, час читання не менше 1) |
| `comments` | array of object | `user_id`, `text` (1-1000 символів), `created_at` |

### Колекція `categories`

| Поле | Тип | Обмеження |
| :--- | :--- | :--- |
| `_id` | ObjectId | первинний ключ |
| `name` | string | не менше 2 символів |
| `slug` | string | шаблон `^[a-z0-9-]+$` |
| `description` | string | опис |
| `tags` | array of string | теги категорії |

## 2. Колекції з валідацією схеми

Для забезпечення цілісності даних на рівні бази даних створено колекції з JSON Schema валідацією. Це дозволяє відхиляти документи, що не відповідають визначеній структурі.

```javascript
db.createCollection("users", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["username", "email", "display_name", "role", "created_at"],
    properties: {
      username:     { bsonType: "string", minLength: 3, maxLength: 30 },
      email:        { bsonType: "string", pattern: "^.+@.+\\..+$" },
      display_name: { bsonType: "string", minLength: 2 },
      role:         { enum: ["author", "reader", "admin"] },
      created_at:   { bsonType: "date" }
    }
  }},
  validationLevel: "strict", validationAction: "error"
});

db.createCollection("categories", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["name", "slug", "tags"],
    properties: {
      name: { bsonType: "string", minLength: 2 },
      slug: { bsonType: "string", pattern: "^[a-z0-9-]+$" },
      description: { bsonType: "string" },
      tags: { bsonType: "array", items: { bsonType: "string" } }
    }
  }}
});

db.createCollection("posts", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["title", "slug", "author_id", "category_id", "content", "status", "created_at", "metadata", "comments"],
    properties: {
      title:       { bsonType: "string", minLength: 5, maxLength: 200 },
      slug:        { bsonType: "string", pattern: "^[a-z0-9-]+$" },
      author_id:   { bsonType: "objectId" },
      category_id: { bsonType: "objectId" },
      tags:        { bsonType: "array", items: { bsonType: "string" } },
      content:     { bsonType: "string", minLength: 20 },
      status:      { enum: ["draft", "published"] },
      created_at:  { bsonType: "date" },
      metadata: {
        bsonType: "object",
        required: ["views", "likes", "reading_time_min"],
        properties: {
          views:            { bsonType: "number", minimum: 0 },
          likes:            { bsonType: "number", minimum: 0 },
          reading_time_min: { bsonType: "number", minimum: 1 }
        }
      },
      comments: {
        bsonType: "array",
        items: {
          bsonType: "object",
          required: ["user_id", "text", "created_at"],
          properties: {
            user_id:    { bsonType: "objectId" },
            text:       { bsonType: "string", minLength: 1, maxLength: 1000 },
            created_at: { bsonType: "date" }
          }
        }
      }
    }
  }}
});
```

![Створення колекцій з валідацією](../screenshots/07-schema.png)

### Перевірка валідації

Скрипт `04_validation_test.js` намагається вставити шість некоректних документів: користувача з роллю `hacker`, користувача з невалідним email, користувача із занадто коротким іменем, пост із занадто короткими назвою та контентом, пост із недопустимим статусом і категорію зі `slug` у неправильному форматі. Усі вони відхиляються сервером з помилкою `Document failed validation`, а кількість документів у колекціях не змінюється.

![Перевірка валідації схеми](../screenshots/07-schemacheck.png)

## 3. Індекси

Скрипт `02_create_indexes.js` створює індекси для пошуку постів за автором, категорією та датою, а також унікальні індекси для `slug` і `email`.

```javascript
db.posts.createIndex({ author_id: 1, created_at: -1 })
db.posts.createIndex({ category_id: 1, created_at: -1 })
db.posts.createIndex({ created_at: -1 })
db.posts.createIndex({ slug: 1 }, { unique: true })
db.users.createIndex({ email: 1 }, { unique: true })
db.posts.getIndexes()
```

| Індекс | Призначення |
|--------|-------------|
| `posts: {author_id: 1, created_at: -1}` | пости автора, відсортовані за датою |
| `posts: {category_id: 1, created_at: -1}` | пости категорії, відсортовані за датою |
| `posts: {created_at: -1}` | стрічка постів за датою та вибірка за діапазоном дат |
| `posts: {slug: 1}` (унікальний) | унікальність ідентифікатора поста в адресі |
| `users: {email: 1}` (унікальний) | унікальність email і швидкий пошук користувача |

![Створені індекси](../screenshots/07-indexes.png)

## 4. Наповнення бази даних

Скрипт `03_seed_data.js` генерує дані детерміновано (власний генератор псевдовипадкових чисел), тому при повторному запуску вони ідентичні. Створено:

- **20 користувачів:** 2 адміністратори, 12 авторів і 6 читачів;
- **10 категорій:** веброзробка, мобільні додатки, бази даних, DevOps, штучний інтелект, хмарні технології, безпека, UX/UI, архітектура ПЗ, тестування;
- **60 постів** на 25 тем, кожен має автора, категорію, теги, лічильники переглядів і лайків;
- **375 коментарів** (вбудовані в пости), тобто в середньому 6.25 коментаря на пост.

Це перевищує мінімальні вимоги (20 користувачів, 10 категорій, не менше 50 постів і 200 коментарів).

![Результат наповнення бази](../screenshots/07-FillTable.png)

## 5. Агрегаційні запити

Запити виконує скрипт `05_aggregations.js`: топ 10 авторів за кількістю постів, популярні категорії за кількістю постів і статистика коментарів (загальна та середня на пост). Імена авторів і назви категорій підтягуються через `$lookup`.

```javascript
db.posts.aggregate([
  { $group: { _id: "$author_id", posts_count: { $sum: 1 }, total_views: { $sum: "$metadata.views" } } },
  { $sort: { posts_count: -1, total_views: -1 } },
  { $limit: 10 },
  { $lookup: { from: "users", localField: "_id", foreignField: "_id", as: "author" } },
  { $project: { _id: 0, author: { $arrayElemAt: ["$author.display_name", 0] }, posts_count: 1, total_views: 1 } }
])

db.posts.aggregate([
  { $group: { _id: "$category_id", posts_count: { $sum: 1 }, avg_views: { $avg: "$metadata.views" } } },
  { $sort: { posts_count: -1 } },
  { $lookup: { from: "categories", localField: "_id", foreignField: "_id", as: "cat" } },
  { $project: { _id: 0, category: { $arrayElemAt: ["$cat.name", 0] }, posts_count: 1,
                avg_views: { $round: ["$avg_views", 0] } } }
])

db.posts.aggregate([
  { $project: { n: { $size: "$comments" } } },
  { $group: { _id: null, posts: { $sum: 1 }, total_comments: { $sum: "$n" },
              avg_per_post: { $avg: "$n" }, max_per_post: { $max: "$n" }, min_per_post: { $min: "$n" } } },
  { $project: { _id: 0, posts: 1, total_comments: 1, avg_per_post: { $round: ["$avg_per_post", 2] },
                max_per_post: 1, min_per_post: 1 } }
])
```

### Топ 10 авторів за кількістю постів

![Топ 10 авторів](../screenshots/07-result1.png)

### Популярні категорії

![Популярні категорії](../screenshots/07-result2.png)

### Статистика коментарів

Усього 375 коментарів у 60 постах, у середньому 6.25 коментаря на пост (запит також виводить мінімальну й максимальну кількість коментарів на пост).

![Статистика коментарів](../screenshots/07-result3.png)

## 6. Вебінтерфейс

Браузер не може напряму звертатися до MongoDB, тому використано серверний прошарок на Express.js (`blog_app/server.js`). Сервер один раз підключається до бази й віддає опубліковані пости у форматі JSON за адресою `/api/posts`, а також роздає статичну сторінку `public/index.html`. Оскільки коментарі вбудовані в документ поста, один запит повертає все потрібне і для списку, і для детального перегляду.

```javascript
const express = require("express");
const { MongoClient, ObjectId } = require("mongodb");

const app = express();
const client = new MongoClient("mongodb://localhost:27017");
let db;

app.use(express.static("public"));

// Список категорій для фільтра
app.get("/api/categories", async (req, res) => {
  res.json(await db.collection("categories").find().sort({ name: 1 }).toArray());
});

// Список постів (з необов'язковим фільтром за категорією)
app.get("/api/posts", async (req, res) => {
  const filter = { status: "published" };
  if (req.query.category && ObjectId.isValid(req.query.category)) {
    filter.category_id = new ObjectId(req.query.category);
  }
  const posts = await db.collection("posts").aggregate([
    { $match: filter },
    { $sort: { created_at: -1 } },
    { $limit: 100 },
    { $lookup: { from: "users", localField: "author_id", foreignField: "_id", as: "author" } },
    { $lookup: { from: "categories", localField: "category_id", foreignField: "_id", as: "category" } },
    { $project: {
        title: 1, created_at: 1, tags: 1,
        views: "$metadata.views",
        comments_count: { $size: "$comments" },
        excerpt: { $substrCP: ["$content", 0, 140] },
        author: { $arrayElemAt: ["$author.display_name", 0] },
        category: { $arrayElemAt: ["$category.name", 0] }
    } }
  ]).toArray();
  res.json(posts);
});

// Детальна інформація про пост з коментарями
app.get("/api/posts/:id", async (req, res) => {
  if (!ObjectId.isValid(req.params.id)) return res.status(400).json({ error: "Невірний id" });
  const posts = db.collection("posts");
  const post = await posts.findOne({ _id: new ObjectId(req.params.id) });
  if (!post) return res.status(404).json({ error: "Пост не знайдено" });

  const ids = [post.author_id, ...post.comments.map(c => c.user_id)];
  const users = await db.collection("users").find({ _id: { $in: ids } }).toArray();
  const names = new Map(users.map(u => [String(u._id), u.display_name]));
  const category = await db.collection("categories").findOne({ _id: post.category_id });

  await posts.updateOne({ _id: post._id }, { $inc: { "metadata.views": 1 } });

  res.json({
    ...post,
    author: names.get(String(post.author_id)),
    category: category ? category.name : null,
    comments: post.comments.map(c => ({ ...c, user: names.get(String(c.user_id)) }))
  });
});

client.connect().then(() => {
  db = client.db("blog");
  app.listen(3000, () => console.log("Відкрийте http://localhost:3000"));
});
```

Клієнтська сторінка (`public/index.html`) завантажує пости з `/api/posts` і відображає їх картками (назва, уривок тексту, теги, кількість переглядів). Є пошук за назвою, уривком і тегами. Клік по картці відкриває вікно з повним текстом, лічильниками й коментарями поста. Усі значення з бази перед вставкою в HTML екрануються функцією `esc()` для захисту від XSS. Якщо API недоступне, сторінка показує резервні демонстраційні дані.

Запуск: у контейнері має працювати MongoDB, а сервер запускається з теки `blog_app` командою `node server.js`, після чого сторінка доступна за адресою `http://localhost:3000`.

**Список постів:**

![Список постів](../screenshots/07-site.png)

**Деталі поста з коментарями:**

![Деталі поста](../screenshots/07-sitedetail.png)

## Висновки

1. Спроєктовано документну схему блог-системи з трьох колекцій (`users`, `posts`, `categories`) за гібридною моделлю: коментарі вбудовано в пости, автор і категорія зберігаються посиланнями, лічильники зберігаються в документах.
2. Колекції створено з валідацією `$jsonSchema` (обов'язкові поля, типи, довжини, шаблони, перелічення). Перевірка показала, що шість некоректних документів відхиляються сервером з помилкою `Document failed validation`.
3. База наповнена реалістичними даними: 20 користувачів, 10 категорій, 60 постів і 375 коментарів.
4. Агрегаційні запити дали статистику за авторами та категоріями (з використанням `$lookup`) і за коментарями: усього 375, у середньому 6.25 на пост.
5. Створено індекси для пошуку постів за автором, категорією та датою, а також унікальні індекси для `slug` і `email`.
6. Реалізовано вебінтерфейс на Express і HTML/JavaScript, який відображає список постів і детальну сторінку з коментарями, отримуючи дані з MongoDB.

Документний підхід виявився зручним для читання постів: усе потрібне для відображення поста, включно з коментарями, міститься в одному документі й отримується одним запитом без об'єднань. Ціною цього є те, що імена авторів і назви категорій доводиться отримувати окремо за посиланнями.

Труднощі: MongoDB для Fedora не має офіційних пакетів, тому її запущено в контейнері Podman. Після перезапуску системи контейнер потрібно запускати знову (`podman start mongo`), а для читання скриптів теку зі скриптами монтовано в контейнер з параметром `:Z` через SELinux.
