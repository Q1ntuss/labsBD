# Лабораторна робота 6. Робота з СУБД MongoDB та реалізація операцій

## Загальна інформація

**Здобувач освіти:** Сасін П.В

**Група:** ІПЗ-31

**Обраний рівень складності:** 1

**Середовище:** Fedora Linux, MongoDB 8.0.40 у контейнері Podman, MongoDB Shell (mongosh) 2.14.3

---

## 1. Встановлення та запуск MongoDB

На Fedora MongoDB запущено в контейнері Podman з постійним томом `mongo_data`, щоб дані зберігалися між запусками.

```bash
podman run -d --name mongo -p 27017:27017 -v mongo_data:/data/db docker.io/library/mongo:8.0
```

Перевірка роботи контейнера та версій:

```bash
podman ps
podman exec mongo mongod --version
podman exec mongo mongosh --version
```

**Результат:** контейнер `mongo` має статус Up, версія MongoDB 8.0.40, версія mongosh 2.14.3.

## 2. Створення бази даних та колекцій

Підключення до бази `library` і створення колекцій. Для колекції `books` задано валідацію схеми (`$jsonSchema`): обов'язкові поля `title`, `author`, `publication_year`, перевірка типів та мінімальних значень.

```bash
podman exec -it mongo mongosh library
```

```javascript
use library
db.createCollection("books")
db.createCollection("authors")
db.createCollection("users")
show collections
```

**Результат:** створено три колекції: `authors`, `books`, `users`.
![collections](../screenshots/06-collections.png)

## 3. Заповнення колекцій даними

У кожну колекцію додано по 10 документів за допомогою `insertMany`. Документи мають різну структуру: у книг є масив `genres`, у користувачів масив `loans` і дата реєстрації `registration_date` типу Date.

### 3.1. Колекція authors

```javascript
db.authors.insertMany([
  { _id:"a1",  name:{first:"Тарас",last:"Шевченко"},     birth:{year:1814,place:"Моринці"},  country:"Україна", languages:["українська","російська"], awards:["Шевченківська премія"] },
  { _id:"a2",  name:{first:"Леся",last:"Українка"},       birth:{year:1871,place:"Новоград-Волинський"}, country:"Україна", languages:["українська"] },
  { _id:"a3",  name:{first:"Іван",last:"Франко"},         birth:{year:1856,place:"Нагуєвичі"}, country:"Україна", languages:["українська","німецька","польська"] },
  { _id:"a4",  name:{first:"Михайло",last:"Коцюбинський"},birth:{year:1864,place:"Вінниця"},  country:"Україна", languages:["українська"] },
  { _id:"a5",  name:{first:"Ліна",last:"Костенко"},      birth:{year:1930,place:"Ржищів"},   country:"Україна", languages:["українська"], awards:["Шевченківська премія","Премія Петрарки"] },
  { _id:"a6",  name:{first:"Василь",last:"Стус"},         birth:{year:1938,place:"Рахнівка"}, country:"Україна", languages:["українська"] },
  { _id:"a7",  name:{first:"Оксана",last:"Забужко"},      birth:{year:1960,place:"Луцьк"},    country:"Україна", languages:["українська","англійська"], awards:["Премія Антоновичів"] },
  { _id:"a8",  name:{first:"Сергій",last:"Жадан"},        birth:{year:1974,place:"Старобільськ"}, country:"Україна", languages:["українська"], awards:["Премія миру німецьких книгарів"] },
  { _id:"a9",  name:{first:"Юрій",last:"Андрухович"},     birth:{year:1960,place:"Івано-Франківськ"}, country:"Україна", languages:["українська","німецька"] },
  { _id:"a10", name:{first:"Ольга",last:"Кобилянська"},   birth:{year:1863,place:"Гура-Гумора"}, country:"Україна", languages:["українська","німецька"] }
 ]);
```

**Результат:** у колекції 10 документів.

![collections](../screenshots/06-fill1.png)

### 3.2. Колекція books

```javascript
db.books.insertMany([
  { title:"Кобзар", authors:["a1"], isbn:"978-966-0001-01", publish_year:1840, genres:["поезія","класика"], publisher:{name:"А-БА-БА-ГА-ЛА-МА-ГА",city:"Київ"}, pages:704, available:true, ratings:[{user:"u1",score:5},{user:"u3",score:4}] },
 { title:"Лісова пісня", authors:["a2"], isbn:"978-966-0002-02", publish_year:1911, genres:["драма","класика"], publisher:{name:"Видавництво Старого Лева",city:"Львів"}, pages:120, available:true, ratings:[{user:"u1",score:5}] },
 { title:"Захар Беркут", authors:["a3"], isbn:"978-966-0003-03", publish_year:1883, genres:["проза","історія"], publisher:{name:"Фоліо",city:"Харків"}, pages:256, available:false, ratings:[{user:"u2",score:4}], series:"Українська класика" },
  { title:"Тіні забутих предків", authors:["a4"], isbn:"978-966-0004-04", publish_year:1911, genres:["проза","класика"], publisher:{name:"Ранок",city:"Харків"}, pages:160, available:true, ratings:[{user:"u4",score:5}] },
  { title:"Маруся Чурай", authors:["a5"], isbn:"978-966-0005-05", publish_year:1979, genres:["поезія"], publisher:{name:"Богдан",city:"Тернопіль"}, pages:192, available:true, ratings:[{user:"u5",score:5},{user:"u2",score:5}] },
  { title:"Палімпсест", authors:["a6"], isbn:"978-966-0006-06", publish_year:1986, genres:["поезія"], publisher:{name:"Каменяр",city:"Львів"}, pages:320, available:true, ratings:[] },
  { title:"Інтернат", authors:["a8"], isbn:"978-966-0008-08", publish_year:2017, genres:["проза","сучасна"], publisher:{name:"Темпора",city:"Київ"}, pages:288, available:false, ratings:[{user:"u7",score:5}], translations:["англійська","німецька"] },
  { title:"Рекреації", authors:["a9"], isbn:"978-966-0009-09", publish_year:1992, genres:["проза","сучасна"], publisher:{name:"Критика",city:"Київ"}, pages:160, available:true, ratings:[{user:"u6",score:3}] },
  { title:"Земля", authors:["a10"], isbn:"978-966-0010-10", publish_year:1902, genres:["проза","класика"], publisher:{name:"Либідь",city:"Київ"}, pages:208, available:true, ratings:[{user:"u3",score:4}] },
  { title:"Польові дослідження з українського сексу", authors:["a7"], isbn:"978-966-0007-07", publish_year:1996, genres:["проза","сучасна"], publisher:{name:"Дніпро",city:"Київ"}, pages:224, available:true, ratings:[{user:"u6",score:3}] }
 ]);
```

**Результат:** у колекції 10 документів, усі пройшли валідацію схеми.

![collections](../screenshots/06-fill2.png)

### 3.3. Колекція users

```javascript
db.users.insertMany([
  { _id:"u1",  name:"Олена Коваль",   email:"olena@example.com",  address:{city:"Луцьк",street:"Лесі Українки 5"},  registered:new Date("2026-01-15"), favorite_genres:["поезія","драма"], loans:[{isbn:"978-966-0001-01",date:new Date("2026-09-01"),returned:true}] },
  { _id:"u2",  name:"Іван Петренко",  email:"ivan@example.com",   address:{city:"Київ",street:"Хрещатик 10"},      registered:new Date("2026-02-03"), favorite_genres:["проза"], loans:[{isbn:"978-966-0003-03",date:new Date("2026-09-05"),returned:false}] },
  { _id:"u3",  name:"Марія Шевчук",   email:"maria@example.com",  address:{city:"Львів",street:"Городоцька 7"},    registered:new Date("2026-02-20"), favorite_genres:["класика","проза"], loans:[] },
  { _id:"u4",  name:"Андрій Бондар",  email:"andriy@example.com", address:{city:"Луцьк",street:"Волі 12"},         registered:new Date("2026-03-11"), favorite_genres:["проза"], loans:[{isbn:"978-966-0004-04",date:new Date("2026-10-10"),returned:false}] },
  { _id:"u5",  name:"Софія Мельник",  email:"sofia@example.com",  address:{city:"Харків",street:"Сумська 3"},      registered:new Date("2026-04-02"), favorite_genres:["поезія"], loans:[] },
  { _id:"u6",  name:"Дмитро Ткачук",  email:"dmytro@example.com", address:{city:"Рівне",street:"Соборна 20"},      registered:new Date("2026-04-18"), favorite_genres:["сучасна"], loans:[{isbn:"978-966-0009-09",date:new Date("2026-11-03"),returned:true}], phone:"0671234567" },
  { _id:"u7",  name:"Наталія Кравець",email:"nataliya@example.com",address:{city:"Київ",street:"Володимирська 8"},registered:new Date("2026-05-09"), favorite_genres:["сучасна","проза"], loans:[] },
  { _id:"u8",  name:"Максим Лисенко", email:"maksym@example.com", address:{city:"Одеса",street:"Дерибасівська 1"},registered:new Date("2026-06-01"), favorite_genres:["історія"], loans:[] },
  { _id:"u9",  name:"Ірина Гончар",   email:"iryna@example.com",  address:{city:"Луцьк",street:"Конякіна 4"},      registered:new Date("2026-07-14"), favorite_genres:["драма","поезія"], loans:[{isbn:"978-966-0001-01",date:new Date("2026-12-01"),returned:false}] },
  { _id:"u10", name:"Тарас Савчук",   email:"taras@example.com",  address:{city:"Тернопіль",street:"Руська 15"},   registered:new Date("2026-08-22"), favorite_genres:["класика"], loans:[] }
 ]);
 
 db.books.countDocuments(); db.authors.countDocuments(); db.users.countDocuments();
```

**Результат:** у колекції 10 документів.

![collections](../screenshots/06-fill3.png)

## 4. CRUD операції

### 4.1. Пошук документів (Read)

```javascript
db.books.find({ publish_year:1911 })                                     // рівність
db.books.find({ pages:{ $gt:200 } }, { title:1, pages:1, _id:0 })        // порівняння + проєкція
db.books.find({ publish_year:{ $gte:1900, $lte:2000 } })                 // діапазон
db.books.find({ genres:{ $in:["поезія","драма"] } })                     // $in по масиву
db.books.find({ $and:[ {publish_year:{$gte:1900}}, {$or:[{genres:"поезія"},{genres:"драма"}]} ] })  // $and / $or
db.books.find({ available:{ $ne:true } })                                // $ne
db.books.find({ genres:{ $not:{ $in:["класика"] } } })                   // $not
db.books.find({ "publisher.city":"Київ" })                               // вкладений документ
db.books.find({ ratings:{ $elemMatch:{ score:5 } } })                    // елемент масиву
db.books.find({ series:{ $exists:true } })                               // різна структура
db.users.find({ "address.city":"Луцьк" }, { name:1, email:1, _id:0 })
db.users.find({ loans:{ $elemMatch:{ returned:false } } }, { name:1, _id:0 })
```
![collections](../screenshots/06-find.png)

### 4.2. Оновлення документів (Update)

```javascript
db.books.updateOne({ isbn:"978-966-0003-03" }, { $set:{ available:true } })                    // одне поле
 db.books.updateOne({ isbn:"978-966-0006-06" }, { $push:{ ratings:{ user:"u8", score:4 } } })    // додати в масив
 db.books.updateMany({ publish_year:{ $lt:1900 } }, { $set:{ classic:true } })                  // багато документів
 db.users.updateOne({ _id:"u1" }, { $set:{ phone:"0501234567" }, $addToSet:{ favorite_genres:"проза" } })
 db.books.updateOne({ isbn:"978-966-0001-01" }, { $inc:{ pages:1 } })
```

**Результат:**
![collections](../screenshots/06-update.png)

### 4.3. Вставка та видалення документів (Create, Delete)

```javascript
db.authors.insertOne({ _id:"a11", name:{first:"Тест",last:"Тестенко"}, birth:{year:1990,place:"Луцьк"}, country:"Україна" });
db.books.insertMany([
 { title:"Тимчасова 1", isbn:"TMP-1", publish_year:2020, genres:["тест"], pages:50, temp:true },
 { title:"Тимчасова 2", isbn:"TMP-2", publish_year:2021, genres:["тест"], pages:60, temp:true },
 { title:"Тимчасова 3", isbn:"TMP-3", publish_year:2022, genres:["тест"], pages:70, temp:true }
]);
db.books.countDocuments();
```

**Результат:** 

![collections](../screenshots/06-create.png)

```javascript
db.authors.deleteOne({ _id:"a11" })                  // за умовою, один документ
db.books.deleteMany({ temp:true })                   // за умовою, кілька документів
db.books.find({ temp:true }).count()                 // перевірка: 0
```

**Результат:** 

![collections](../screenshots/06-delete.png)

## 5. Індекси та порівняння продуктивності

### 5.1. Запит без індексу

**Збільшуємо кількість даних для наглядності:**

![data](../screenshots/06-extradata.png)

**Створюємо допоміжню функцію для вимірювання:**

![data](../screenshots/06-func.png)

Запит пошуку книг автора виконано до створення індексів. Для аналізу використано `explain("executionStats")`.

```javascript
db.books.dropIndexes()
 db.books.getIndexes()
 
 measure("Q1 рік",   db.books.find({ publish_year:1950 }))
 measure("Q2 жанр+рік", db.books.find({ genres:"поезія", publish_year:{ $gte:2000 } }))
 measure("Q3 ISBN",  db.books.find({ isbn:"BULK-150000" }))
```

**Результат:**

![collections](../screenshots/06-noIndex.png)

### 5.2. Створення трьох індексів

```javascript
db.books.createIndex({ publish_year: 1 })                      // 1) одинарний
db.books.createIndex({ genres: 1, publish_year: -1 })          // 2) складений (multikey по масиву)
db.books.createIndex({ isbn: 1 }, { unique: true })            // 3) унікальний
db.books.getIndexes();
```

- `publish_year_1`: простий індекс для пошуку за роком видання.
- `genres_1_publish_year_-1`: складений індекс для пошуку за жанром і сортування за роком.
- `isbn_1`: унікальний індекс, який також запобігає дублюванню ISBN.

**Результат:** список індексів містить автоматичний `_id_` та три створені.

![collections](../screenshots/06-indexes.png)

### 5.3. Запит з індексом

Той самий запит повторено після створення індексів.

```javascript
 db.books.getIndexes()
 
 measure("Q1 рік",   db.books.find({ publish_year:1950 }))
 measure("Q2 жанр+рік", db.books.find({ genres:"поезія", publish_year:{ $gte:2000 } }))
 measure("Q3 ISBN",  db.books.find({ isbn:"BULK-150000" }))
```

**Результат:** 

![collections](../screenshots/06-withIndex.png)

### 5.4. Порівняння

| Показник | Без індексу (COLLSCAN) | З індексом (IXSCAN) |
|---|---|---|
| Стадія виконання | COLLSCAN | IXSCAN |
| Перевірено документів | 20010 | 1600 |
| Повернуто документів | 1600 | 1600 |
| Час виконання | 93 мс | 11 мс |
| Ключів перевірено | 0 | 1600 |

На такому обсязі даних (20 000 документів) різниця в часі виконання вже є суттєвою: запит із використанням індексу виконується приблизно у 8,5 раза швидше (11 мс проти 93 мс). Кількість перевірених документів зменшилась з 20 010 до 1 600, тобто MongoDB перевіряє лише ті записи, які відповідають умові пошуку, а не всю колекцію. Це підтверджує, що індекси особливо ефективні для великих колекцій та високоселективних запитів.

## Висновки

У ході роботи я встановив MongoDB (у контейнері Podman), створив базу даних `library` з трьома колекціями та заповнив їх документами з вкладеними полями й масивами. Виконав базові CRUD-операції: вставку, пошук з різними умовами, оновлення та видалення. Створив три індекси та порівняв виконання запиту з індексом і без нього за допомогою `explain`. Також побачив, як валідація схеми `$jsonSchema` контролює структуру документів у колекції.

**Самооцінка**: 3

**Обгрунтування**: Виконано всі завдання рівня 1: встановлення, створення бази та колекцій, по 10 документів у кожній, CRUD-операції, три індекси та порівняння продуктивності запитів.
