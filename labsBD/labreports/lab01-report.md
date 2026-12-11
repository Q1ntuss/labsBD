# Лабораторна робота 1. Робота з СУБД PostgreSQL та основи SQL

## Загальна інформація

**Здобувач освіти:** Сасін П.В

**Група:** ІПЗ-31

**Обраний рівень складності:** 1

## Виконання завдань

### Отримати всі записи з таблиці customers.

```sql
SELECT * 
FROM customers;
```
Результат: Отримано 15 записів клієнтів, включаючи як фізичних осіб, так і юридичні особи з різних міст України.
![Result](../screenshots/1.png)

### Вивести лише назви та ціни товарів з таблиці products.

```sql
SELECT product_name, unit_price
FROM products
```

Результат: Отримано 25 записів товарів і їх ціни.
![Result](../screenshots/2.png)

### Показати контактні дані всіх співробітників(імя,прізвище,телефон,email).

```sql
SELECT first_name,last_name,phone,email
FROM employees
```

Результат:Отримано 8 записів з контактними даними співробітників.
![Result](../screenshots/3.png)
### Знайти всіх клієнтів з міста Київ

```sql
SELECT contact_name
FROM customers
WHERE city = 'Київ';
```

Результат: Отримано 4 записи клієнтів з міста Київ.
![Result](../screenshots/4.png)
### Вивести товари, які коштують більше 25000 грн.

```sql
SELECT product_name
FROM products
WHERE unit_price > 25000;
```

Результат: Отримано 13 записів товарів вартістю більше 25000 грн.
![Result](../screenshots/5.png)
### Показати всі замовлення зі статусом 'delivered'.

```sql
SELECT order_id
FROM orders
WHERE order_status = 'delivered';
```

Результат:Отримано 26 записів доставлених замовлень.
![Result](../screenshots/6.png)
### Знайти співробітників,які працюють у відділі продажів.

```sql
SELECT employee_id
FROM employees
WHERE title 
LIKE '%продаж%';
```

Результат: Отримано 3 записи співробітників у відділі продажів.
![Result](../screenshots/7.png)
### Відсортувати товари за зростанням ціни

```sql
SELECT product_name
FROM products
ORDER BY unit_price;
```

Результат: Отримано 25 записів товарів впорядкованих зростанням ціни.
![Result](../screenshots/8.png)
### Показати клієнтів в алфавітному порядку за іменем контактної особи.

```sql
SELECT contact_name
FROM customers 
ORDER BY contact_name;
```

Результат: Отриано 15 записів клієнтів в алфавітному порядку.
![Result](../screenshots/9.png)
### Вивести замовлення від найновіших до найстаріших.

```sql
SELECT order_id
FROM orders
ORDER BY order_date desc;
```

Результат: Отримано 31 запис замовлень від найновіших до найстаріших.
![Result](../screenshots/10.png)
### Показати перші 10 найдорожчих товарів.

```sql
SELECT product_name
FROM products 
ORDER BY unit_price desc
LIMIT 10;
```

Результат: Отримано 10 записів найдорожчих товарів.
![Result](../screenshots/11.png)
### Вивести 5 останніх замовлень

```sql
SELECT order_id
FROM orders
ORDER BY order_date desc
LIMIT 5;
```

Результат: Отримано 5 найновіших замовлень.
![Result](../screenshots/12.png)
### Отримати перших 8 клієнтів в алфавітному порядку.

```sql
SELECT contact_name
FROM customers
ORDER BY contact_name
LIMIT 8;
```

Результат: Отримали 8 записів клієнтів в алфавітному порядку.
![Result](../screenshots/13.png)

## Висновки

**Самооцінка**: [3]

**Обгрунтування**: [Всі завдання рівня 1 виконано і освоєнно базові SQL-запити]
