# 🍔 ByteBite – Full Stack Food Ordering Web Application

![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.0-green?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/Database-Neon_PostgreSQL-blue?logo=postgresql&logoColor=white)
![Razorpay](https://img.shields.io/badge/Payments-Razorpay-blue?logo=razorpay&logoColor=white)
![Render](https://img.shields.io/badge/Hosted_on-Render-purple?logo=render&logoColor=white)
![Status](https://img.shields.io/badge/Status-Live-success)
![Admin Dashboard](https://img.shields.io/badge/Admin-Dashboard-blue)
![Authentication](https://img.shields.io/badge/Auth-Custom_Login-orange)

🌐 **Live Website**  
👉 https://bytebiteapp.onrender.com/

---

## 📖 Project Description

**ByteBite** is a full-stack food ordering platform built using **Django**, designed to simulate a real-world online food delivery system.

The application allows:
- Customers to browse restaurants and menus
- Add items to a cart and checkout
- Complete payments using **Razorpay (test mode)**
- Admins to manage restaurants and menu items through a **custom admin dashboard**

This project emphasizes **clean UI**, **state handling**, **secure backend logic**, and **production deployment practices**.

---

## 🎯 Goals of the Project

- Build a complete end-to-end food ordering workflow
- Implement real-world cart and payment behavior
- Avoid Django Admin and create a **custom admin UI**
- Deploy a production-ready Django application
- Handle mobile UX issues and edge cases
- Gain hands-on experience with cloud hosting and databases

---

## ✨ Core Features

### 👤 Authentication System
- Custom **Sign Up & Sign In**
- Session-based authentication
- CSRF-protected forms
- Password strength feedback
- Toggle password visibility

### 🍽️ Restaurants
- List of restaurants with:
  - Name
  - Cuisine tags
  - Rating
  - Location link
- Responsive restaurant card layout
- Search and filter support

### 📋 Menu Management
- Menu items per restaurant
- Veg / Non-Veg classification
- Price, description, and image support
- Admin-controlled CRUD operations

### 🛒 Cart System
- Add / remove items dynamically
- Quantity increment & decrement
- Cart total updates instantly
- Cart state preserved during navigation
- Cart resets after successful payment

### 💳 Razorpay Checkout (Test Mode)
- Order summary before payment
- Secure Razorpay checkout
- Payment success confirmation
- Redirect after checkout
- Handles double-click and reload edge cases

### 🧑‍💼 Custom Admin Dashboard
- No Django Admin used
- Separate admin layout & UI
- Manage:
  - Restaurants
  - Menu items
- Modal-based forms
- Success & error feedback messages
---

## 🧠 Technical Concepts Used

### Backend (Django)
- Django views & URL routing
- Template inheritance
- Custom models & relationships
- Form validation
- CSRF protection
- Session handling
- Conditional rendering

### Frontend
- HTML5 templates
- CSS3 with variables (theming)
- Flexbox & CSS Grid
- Vanilla JavaScript
- DOM manipulation
- Modal lifecycle handling
- Dynamic search & filtering

### Payments
- Razorpay SDK (Test Mode)
- Secure checkout flow
- Post-payment cart cleanup
- Preventing duplicate submissions

### Database
- PostgreSQL hosted on **Neon**
- Cloud-managed, serverless database
- Production-ready schema

### Deployment
- **Render**
- Build & start commands configured
- Environment variables for secrets
- Static files collection
- Production database connection

---

## 🗂️ Project Structure (High Level)
```
ByteBite/
│
├── ByteBite/                 # Django project config
│   ├── urls.py
│   └── settings.py
│
├── delivery/                 # Main application
│   ├── static/
│   │   ├── CSS/
│   │   │   └── styles.css
│   │   ├── images/
│   │   │   ├── auth-bg.webp
│   │   │   └── favicon.ico
│   │   └── js/
│   │       ├── auth.js
│   │       ├── cart.js
│   │       ├── modal.js
│   │       └── theme.js
│   │
│   ├── templates/
│   │   ├── 404.html
│   │   ├── 500.html
│   │   ├── admin_home.html
│   │   ├── base.html
│   │   ├── cart.html
│   │   ├── customer_home.html
│   │   ├── index.html
│   │   ├── show_restaurants.html
│   │   ├── update_menu.html
│   │   └── view_menu.html
│   │
│   ├── models.py
│   ├── urls.py
│   └── views.py
```
---

## 🔐 Environment Variables

The following environment variables are required:

```env
SECRET_KEY=your_django_secret_key
DEBUG=False
DATABASE_URL=your_neon_postgres_url
RAZORPAY_KEY_ID=your_test_key
RAZORPAY_KEY_SECRET=your_test_secret
```
---
### 📈 Future Enhancements

- Order history per user
- Email confirmations
- Image uploads instead of image URLs
- Pagination & performance tuning
- Razorpay webhook verification
- Role-based admin permissions

---

### 👨‍💻 Author

**Shikhin R Gowda**
Full-Stack Developer

This project was built as a learning-focused yet production-deployed application, showcasing real-world full-stack development skills.
