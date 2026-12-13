# Лабораторна робота 2. Створення складних SQL запитів

## Загальна інформація

**Здобувач освіти:** [Сасін П.В]

**Група:** [ІПЗ-31]

**Обраний рівень складності:** [1]

## Виконання завдань

### Рівень 1

#### 1. З'єднання таблиць

**Завдання 1.1:**Створити запити з використанням INNER JOIN для отримання інформації з кількох пов'язаних таблиць

```sql
SELECT orders.order_id, customers.contact_name, orders.order_date
FROM orders
INNER JOIN customers ON orders.customer_id = customers.customer_id;
```

**Результат виконання:**
![Result](../screenshots/2.1.png)

**Пояснення:** Опишіть, що робить цей запит та які таблиці з'єднуються.
INNER JOIN залишає тільки ті рядки, де customer_id таблиць orders і customers збігається.


**Завдання 1.2:**Використати LEFT JOIN для включення всіх записів з головної таблиці

```sql
SELECT customers.contact_name, orders.order_id
FROM customers
LEFT JOIN orders ON customers.customer_id = orders.customer_id;
```

**Результат виконання:**
![Result](../screenshots/2.2.png)

**Пояснення:** Поясніть різницю між INNER JOIN та LEFT JOIN на цьому прикладі.
INNER JOIN вимагає виконання умови ON для обох таблиць одночасно(лише рядки де є збіг customer_id),а LEFT JOIN вибирає всі рядки з лівої таблиці,з збігом у правій таблиці і без.Це дозволяє показати всіх покупців,навіть якщо збігів немає(нічого не куплено)—SQL підставить NULL замість даних.


**Завдання 1.3:**Створити запит з множинними з'єднаннями (мінімум 3 таблиці)

```sql
SELECT 
    orders.order_id,
    customers.contact_name AS client,
    employees.first_name || ' ' || employees.last_name AS manager,
    products.product_name,
    order_items.quantity,
    (order_items.quantity * products.unit_price) AS total_item_price
FROM orders
INNER JOIN customers ON orders.customer_id = customers.customer_id
INNER JOIN employees ON orders.employee_id = employees.employee_id
INNER JOIN order_items ON orders.order_id = order_items.order_id
INNER JOIN products ON order_items.product_id = products.product_id;
```

**Результат виконання:**
![Result](../screenshots/2.3.png)

**Аналіз запиту:** таблиця orders є центральною ланкою, до якої приєднуються дані клієнта(customers) та співробітника (employees), а потім — таблиця order_items, що створює зв'язок 1:Багато (одне замовлення — багато товарів). Останнім кроком приєднується таблиця products для отримання назв та цін.



#### 2. Агрегатні функції

**Завдання 2.1:** Використати функції COUNT, SUM, AVG, MIN, MAX для обчислення статистичних показників

```sql
SELECT 
    COUNT(DISTINCT order_id) AS total_unique_orders,
    SUM(quantity) AS total_items_sold,
    AVG(quantity) AS avg_quantity_per_line_item,
    MIN(quantity) AS min_quantity_in_one_line,
    MAX(quantity) AS max_quantity_in_one_line
FROM order_items;
```

**Результат виконання:**
Отримали статистику замовлень використовуючи дані з таблиці order_items:
![Result](../screenshots/2.4.png)

**Завдання 2.2:** Створити запити з GROUP BY для групування даних за різними критеріями

```sql
SELECT 
    products.product_name, 
    SUM(order_items.quantity) AS total_sold
FROM order_items
INNER JOIN products ON order_items.product_id = products.product_id
GROUP BY products.product_name;
```

**Результат виконання:**
Отримали кількість проданих товарів згрупованих за іменами:
![Result](../screenshots/2.5.png)

**Завдання 2.3:** Застосувати HAVING для фільтрації груп за умовами

```sql
SELECT city, COUNT(*) AS client_count
FROM customers
GROUP BY city
HAVING COUNT(*) > 2;
```

**Результат виконання:**
Отримали список міст з кількістю клієнтів>2:
![Result](../screenshots/2.6.png)



#### 3. Базові підзапити

**Завдання 3.1:** Створити підзапит у розділі WHERE для фільтрації записів

```sql
SELECT product_name, unit_price
FROM products
WHERE unit_price > (SELECT AVG(unit_price) FROM products);
```

**Результат виконання:**
Отримали список товарів дорожче ніж середня ціна:
![Result](../screenshots/2.7.png)

**Завдання 3.2:**Використати підзапит у розділі SELECT для додавання обчислювальних полів

```sql
SELECT 
    product_name, 
    unit_price,
    (SELECT AVG(unit_price) FROM products) AS average_market_price
FROM products;
```

**Результат виконання:**
До попереднього запиту додали відображення середньої ціни
![Result](../screenshots/2.8.png)

**Завдання 3.3:** Реалізувати запит з використанням операторів IN та EXISTS

```sql
SELECT c.contact_name
FROM customers c
WHERE c.customer_id IN (
    SELECT o.customer_id
    FROM orders o
    WHERE EXISTS (
        SELECT 1
        FROM order_items oi
        WHERE oi.order_id = o.order_id
        AND oi.quantity > 5
    )
);
```

**Результат виконання:**
Отримали ім'я покупця який замовив більше 5 одиниць одного товару
![Result](../screenshots/2.9.png)

## Висновки

**Самооцінка**: [3]

**Обгрунтування**: [Виконані всі завданя 1 рівня і освоєні наички створення складних SQL запитів]
