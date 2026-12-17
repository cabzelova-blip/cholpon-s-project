# My Shop: ÉLÉGANCE

Student: Cholpon Abzelova

My shop sells: lifestyle products, technology, and accessories.

## 1. Backend

### What is a backend?

A backend is the part of a website that works behind the scenes. It processes requests, works with data, and sends responses to the website. Visitors do not normally see it.

### What will the backend of my shop do? (3 things)

- It will show product information, such as names, prices, and categories.
- It will manage users and their orders.
- It will calculate order totals and save order information.

### What is a request? Example from my shop.

A request is a message sent from the website to the backend asking it to do something. For example, when a customer opens the products page, the website can request the list of available products.

### What is a response? Example from my shop.

A response is the information sent back by the backend after it processes a request. For example, the backend can send the product names, prices, and images so the website can display them.

### A user opens my shop page. What happens? (page → backend → database → backend → page)

The user opens the shop page. The page sends a request to the backend. The backend asks the database for product information. The database returns the information to the backend. The backend sends a response to the page, and the page displays the products.

## 2. Database

![ÉLÉGANCE Database Diagram](database(1).png)

### What does each table store?

- **products** stores information about each product, including its name, price, category, and stock quantity.
- **users** stores information about customers, including their ID, name, and email.
- **orders** stores purchases. Each order connects a customer with a product and records the quantity.

### What is a primary key? Example from my tables.

A primary key is a column that has a unique value for every row in a table. For example, `products.id` identifies each product, and `users.id` identifies each user.

### How does the table orders connect users and products?

The `orders` table has `user_id` and `product_id` columns. `user_id` refers to `users.id`, and `product_id` refers to `products.id`. These links show which user bought which product. The `quantity` column stores how many items were ordered.

---

**Note:** This is a front-end school project demo. The shopping cart works in the browser, but there is no real server, database connection, account system, or payment processing yet.
