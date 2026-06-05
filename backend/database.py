# ============================================
# AI CRM SYSTEM - DATABASE LAYER (COMPLETE)
# ============================================

import sqlite3
import os
from datetime import datetime, timedelta
import hashlib
import secrets
import requests
import json

# Database path
DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'database', 'crm.db')

def get_connection():
    """Get database connection"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)

# ===== PASSWORD HELPER FUNCTIONS =====

def hash_password(password):
    """Simple password hashing using SHA256 with salt"""
    salt = secrets.token_hex(16)
    hash_obj = hashlib.sha256((password + salt).encode())
    return f"{salt}:{hash_obj.hexdigest()}"

def verify_password(plain_password, hashed_password):
    """Verify password against hash"""
    try:
        salt, stored_hash = hashed_password.split(':')
        hash_obj = hashlib.sha256((plain_password + salt).encode())
        return hash_obj.hexdigest() == stored_hash
    except:
        return False

# ===== DATABASE CREATION =====

def create_tables():
    """Create all database tables"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Customers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            address TEXT,
            total_purchases REAL DEFAULT 0,
            total_orders INTEGER DEFAULT 0,
            last_purchase_date TEXT,
            registered_date TEXT NOT NULL,
            status TEXT DEFAULT 'active'
        )
    ''')
    
    # Interactions table (for AI sentiment)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            interaction_type TEXT NOT NULL,
            message TEXT NOT NULL,
            sentiment TEXT,
            sentiment_score REAL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
        )
    ''')
    
    # Products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL
        )
    ''')
    
    # Purchases table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1,
            amount REAL NOT NULL,
            purchase_date TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    # AI Predictions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            prediction_type TEXT NOT NULL,
            prediction_value TEXT,
            confidence REAL,
            predicted_at TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
        )
    ''')
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT DEFAULT 'agent',
            is_active BOOLEAN DEFAULT 1,
            created_at TEXT NOT NULL,
            last_login TEXT
        )
    ''')
    
    # Activity log table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_name TEXT NOT NULL,
            action TEXT NOT NULL,
            entity_type TEXT,
            entity_id INTEGER,
            details TEXT,
            ip_address TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # User sessions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Notifications table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            type TEXT NOT NULL,
            message TEXT NOT NULL,
            sent_at TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ All database tables created successfully!")

def insert_sample_data():
    """Insert sample data for testing"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if customers exist
    cursor.execute("SELECT COUNT(*) FROM customers")
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Sample customers
        sample_customers = [
            ("John Smith", "john@email.com", "555-0101", "123 Main St", 1250.00, 5, "2024-05-15", datetime.now().isoformat(), "active"),
            ("Sarah Johnson", "sarah@email.com", "555-0102", "456 Oak Ave", 890.00, 3, "2024-05-20", datetime.now().isoformat(), "active"),
            ("Mike Brown", "mike@email.com", "555-0103", "789 Pine Rd", 2340.00, 8, "2024-05-10", datetime.now().isoformat(), "active"),
            ("Lisa Davis", "lisa@email.com", "555-0104", "321 Elm St", 450.00, 2, "2024-05-25", datetime.now().isoformat(), "inactive"),
            ("David Wilson", "david@email.com", "555-0105", "654 Cedar Ln", 1670.00, 6, "2024-05-18", datetime.now().isoformat(), "active"),
        ]
        
        cursor.executemany('''
            INSERT INTO customers (name, email, phone, address, total_purchases, total_orders, last_purchase_date, registered_date, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_customers)
        
        # Sample products
        sample_products = [
            ("Laptop", "Electronics", 999.99),
            ("Mouse", "Electronics", 25.99),
            ("Keyboard", "Electronics", 49.99),
            ("Monitor", "Electronics", 299.99),
            ("Desk Chair", "Furniture", 199.99),
            ("Notebook", "Stationery", 4.99),
        ]
        
        cursor.executemany('''
            INSERT INTO products (name, category, price)
            VALUES (?, ?, ?)
        ''', sample_products)
        
        # Sample interactions for AI
        sample_interactions = [
            (1, "feedback", "Great product, very happy with my purchase!", "positive", 0.8, datetime.now().isoformat()),
            (2, "feedback", "Good service, would recommend", "positive", 0.6, datetime.now().isoformat()),
            (3, "complaint", "Delivery was late and product arrived damaged", "negative", -0.7, datetime.now().isoformat()),
            (4, "feedback", "Product is okay, nothing special", "neutral", 0.0, datetime.now().isoformat()),
            (1, "feedback", "Customer support was very helpful", "positive", 0.9, datetime.now().isoformat()),
        ]
        
        cursor.executemany('''
            INSERT INTO interactions (customer_id, interaction_type, message, sentiment, sentiment_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', sample_interactions)
        
        conn.commit()
        print("✅ Sample customer data inserted!")
    
    conn.close()

def create_default_admin():
    """Create default admin user if none exists"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Create admin user
        admin_password = hash_password("admin123")
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, full_name, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', ("admin", "admin@crm.com", admin_password, "System Administrator", "admin", 1, datetime.now().isoformat()))
        
        # Create manager user
        manager_password = hash_password("manager123")
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, full_name, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', ("manager", "manager@crm.com", manager_password, "Sales Manager", "manager", 1, datetime.now().isoformat()))
        
        # Create agent user
        agent_password = hash_password("agent123")
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, full_name, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', ("agent", "agent@crm.com", agent_password, "Support Agent", "agent", 1, datetime.now().isoformat()))
        
        conn.commit()
        print("✅ Default users created!")
        print("   Admin: admin / admin123")
        print("   Manager: manager / manager123")
        print("   Agent: agent / agent123")
    
    conn.close()

# ===== CUSTOMER CRUD OPERATIONS =====

def get_all_customers():
    """Get all customers"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM customers ORDER BY name")
    customers = cursor.fetchall()
    conn.close()
    
    return [{
        "id": c[0],
        "name": c[1],
        "email": c[2],
        "phone": c[3],
        "address": c[4],
        "total_purchases": c[5],
        "total_orders": c[6],
        "last_purchase_date": c[7],
        "registered_date": c[8],
        "status": c[9]
    } for c in customers]

def get_customer_by_id(customer_id):
    """Get single customer by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM customers WHERE id = ?", (customer_id,))
    customer = cursor.fetchone()
    conn.close()
    
    if customer:
        return {
            "id": customer[0],
            "name": customer[1],
            "email": customer[2],
            "phone": customer[3],
            "address": customer[4],
            "total_purchases": customer[5],
            "total_orders": customer[6],
            "last_purchase_date": customer[7],
            "registered_date": customer[8],
            "status": customer[9]
        }
    return None

def get_customer_by_email(email):
    """Get customer by email"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM customers WHERE email = ?", (email,))
    customer = cursor.fetchone()
    conn.close()
    
    if customer:
        return {
            "id": customer[0],
            "name": customer[1],
            "email": customer[2],
            "phone": customer[3],
            "address": customer[4],
            "total_purchases": customer[5],
            "total_orders": customer[6],
            "status": customer[9]
        }
    return None

def add_customer(name, email, phone, address):
    """Add new customer"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO customers (name, email, phone, address, registered_date, status)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (name, email, phone, address, datetime.now().isoformat(), "active"))
    
    conn.commit()
    customer_id = cursor.lastrowid
    conn.close()
    
    return get_customer_by_id(customer_id)

def update_customer(customer_id, name, email, phone, address, status):
    """Update customer"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE customers 
        SET name = ?, email = ?, phone = ?, address = ?, status = ?
        WHERE id = ?
    ''', (name, email, phone, address, status, customer_id))
    
    conn.commit()
    conn.close()
    return get_customer_by_id(customer_id)

def delete_customer(customer_id):
    """Delete customer"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
    conn.commit()
    conn.close()
    return True

def search_customers(search_term):
    """Search customers by name or email"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM customers 
        WHERE name LIKE ? OR email LIKE ?
        ORDER BY name
    ''', (f'%{search_term}%', f'%{search_term}%'))
    
    customers = cursor.fetchall()
    conn.close()
    
    return [{
        "id": c[0],
        "name": c[1],
        "email": c[2],
        "phone": c[3],
        "address": c[4],
        "total_purchases": c[5],
        "total_orders": c[6],
        "status": c[9]
    } for c in customers]

# ===== AI FEATURES - SENTIMENT ANALYSIS =====

def analyze_sentiment(text):
    """Simple AI sentiment analysis using keyword matching"""
    text_lower = text.lower()
    
    positive_words = ['good', 'great', 'excellent', 'amazing', 'love', 'happy', 'satisfied', 'awesome', 'perfect', 'wonderful', 'helpful', 'best', 'fantastic', 'outstanding']
    negative_words = ['bad', 'poor', 'terrible', 'hate', 'unhappy', 'dissatisfied', 'awful', 'horrible', 'disappointed', 'worst', 'damaged', 'late', 'broken', 'useless']
    
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)
    
    total = positive_count + negative_count
    if total == 0:
        return "neutral", 0.0
    
    score = (positive_count - negative_count) / total
    
    if score > 0.2:
        return "positive", round(score, 2)
    elif score < -0.2:
        return "negative", round(score, 2)
    else:
        return "neutral", round(score, 2)

def add_interaction(customer_id, interaction_type, message):
    """Add a customer interaction with AI sentiment analysis"""
    conn = get_connection()
    cursor = conn.cursor()
    
    sentiment, sentiment_score = analyze_sentiment(message)
    
    cursor.execute('''
        INSERT INTO interactions (customer_id, interaction_type, message, sentiment, sentiment_score, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (customer_id, interaction_type, message, sentiment, sentiment_score, datetime.now().isoformat()))
    
    conn.commit()
    interaction_id = cursor.lastrowid
    conn.close()
    
    # Send confirmation notification
    customer = get_customer_by_id(customer_id)
    if customer and customer['phone']:
        send_feedback_confirmation(customer['phone'], customer['name'], sentiment, sentiment_score)
    
    return {"id": interaction_id, "sentiment": sentiment, "score": sentiment_score}

def get_customer_interactions(customer_id):
    """Get all interactions for a customer"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM interactions 
        WHERE customer_id = ? 
        ORDER BY created_at DESC
    ''', (customer_id,))
    interactions = cursor.fetchall()
    conn.close()
    
    return [{
        "id": i[0],
        "customer_id": i[1],
        "interaction_type": i[2],
        "message": i[3],
        "sentiment": i[4],
        "sentiment_score": i[5],
        "created_at": i[6]
    } for i in interactions]

def get_all_interactions():
    """Get all interactions for AI dashboard"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT i.*, c.name as customer_name
        FROM interactions i
        JOIN customers c ON i.customer_id = c.id
        ORDER BY i.created_at DESC
        LIMIT 50
    ''')
    interactions = cursor.fetchall()
    conn.close()
    
    return [{
        "id": i[0],
        "customer_id": i[1],
        "customer_name": i[8],
        "interaction_type": i[2],
        "message": i[3],
        "sentiment": i[4],
        "sentiment_score": i[5],
        "created_at": i[6]
    } for i in interactions]

def calculate_customer_health_score(customer_id):
    """AI calculates customer health score (0-100)"""
    customer = get_customer_by_id(customer_id)
    if not customer:
        return None
    
    interactions = get_customer_interactions(customer_id)
    
    score = 50
    
    if customer['total_purchases'] > 1000:
        score += 20
    elif customer['total_purchases'] > 500:
        score += 10
    elif customer['total_purchases'] > 100:
        score += 5
    
    if customer['total_orders'] > 5:
        score += 10
    elif customer['total_orders'] > 2:
        score += 5
    
    if interactions:
        avg_sentiment = sum(i['sentiment_score'] for i in interactions) / len(interactions)
        score += avg_sentiment * 20
    
    if customer['last_purchase_date']:
        last_purchase = datetime.fromisoformat(customer['last_purchase_date'])
        days_since = (datetime.now() - last_purchase).days
        if days_since < 30:
            score += 10
        elif days_since < 60:
            score += 5
    
    if customer['status'] == 'inactive':
        score -= 20
    
    return max(0, min(100, round(score)))

def get_all_customer_health():
    """Get health scores for all customers"""
    customers = get_all_customers()
    health_data = []
    
    for customer in customers:
        health_score = calculate_customer_health_score(customer['id'])
        
        if health_score >= 70:
            status = "Healthy"
        elif health_score >= 40:
            status = "At Risk"
        else:
            status = "Critical"
        
        health_data.append({
            "customer_id": customer['id'],
            "customer_name": customer['name'],
            "health_score": health_score,
            "status": status,
            "total_purchases": customer['total_purchases'],
            "total_orders": customer['total_orders']
        })
    
    return health_data

def get_sentiment_summary():
    """Get overall sentiment summary"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT sentiment, COUNT(*) as count, AVG(sentiment_score) as avg_score
        FROM interactions
        GROUP BY sentiment
    ''')
    results = cursor.fetchall()
    conn.close()
    
    summary = {}
    for row in results:
        summary[row[0]] = {
            "count": row[1],
            "avg_score": round(row[2], 2) if row[2] else 0
        }
    
    return summary

def get_ai_insights():
    """Generate AI-powered business insights"""
    customers = get_all_customers()
    health_data = get_all_customer_health()
    sentiment_summary = get_sentiment_summary()
    
    insights = []
    
    at_risk = [h for h in health_data if h['status'] != "Healthy"]
    if at_risk:
        insights.append({
            "type": "warning",
            "title": f"{len(at_risk)} Customer(s) Need Attention",
            "message": f"Customers {', '.join([c['customer_name'] for c in at_risk[:3]])} have low health scores."
        })
    
    if sentiment_summary.get('negative', {}).get('count', 0) > 0:
        insights.append({
            "type": "alert",
            "title": "⚠️ Negative Feedback Detected",
            "message": f"{sentiment_summary['negative']['count']} negative interaction(s) found."
        })
    
    if sentiment_summary.get('positive', {}).get('count', 0) > 0:
        insights.append({
            "type": "success",
            "title": "✅ Positive Customer Feedback",
            "message": f"{sentiment_summary['positive']['count']} positive interaction(s) detected."
        })
    
    top_customers = sorted(health_data, key=lambda x: x['health_score'], reverse=True)[:3]
    if top_customers:
        insights.append({
            "type": "success",
            "title": "🏆 Star Customers",
            "message": f"{top_customers[0]['customer_name']} is your healthiest customer with {top_customers[0]['health_score']}% score!"
        })
    
    total_revenue = sum(c['total_purchases'] for c in customers)
    avg_revenue = total_revenue / len(customers) if customers else 0
    insights.append({
        "type": "info",
        "title": "💰 Revenue Insight",
        "message": f"Average customer value: ${avg_revenue:.2f}."
    })
    
    return insights

# ===== CUSTOMER PORTAL FUNCTIONS =====

def create_customer_user(customer_id, password):
    """Create login account for customer"""
    customer = get_customer_by_id(customer_id)
    if not customer:
        return False
    
    password_hash = hash_password(password)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, full_name, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (f"cust_{customer_id}", customer['email'], password_hash, customer['name'], "customer", 1, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        return True
    except:
        conn.close()
        return False

def get_customer_feedback(customer_id):
    """Get all feedback from a customer"""
    return get_customer_interactions(customer_id)

def add_customer_feedback(customer_id, message, rating=None):
    """Add feedback from customer with optional rating"""
    sentiment, score = analyze_sentiment(message)
    
    full_message = message
    if rating:
        full_message = f"[Rating: {rating}/5] {message}"
    
    return add_interaction(customer_id, "customer_feedback", full_message)

def get_ai_response_for_feedback(sentiment, score):
    """Generate AI response based on sentiment"""
    if sentiment == "positive":
        return {
            "message": "Thank you for your positive feedback! We're thrilled to hear you had a great experience. 🌟",
            "action": "We'll share this with our team to keep up the good work!"
        }
    elif sentiment == "negative":
        return {
            "message": "We're sorry to hear about your experience. 😔",
            "action": "Our support team will contact you within 24 hours to resolve this issue.",
            "ticket_created": True
        }
    else:
        return {
            "message": "Thank you for your feedback! We appreciate your input. 📝",
            "action": "We're always looking to improve our products and services."
        }

# ===== SMS / WHATSAPP NOTIFICATIONS =====

# SMS Configuration (Free tier for demo)
ADMIN_PHONE = "+250780000000"  # Replace with actual admin number

def send_sms(phone_number, message):
    """Send SMS notification (placeholder - replace with actual SMS API)"""
    print(f"📱 SMS to {phone_number}: {message}")
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO notifications (customer_id, type, message, sent_at, status)
        VALUES (?, ?, ?, ?, ?)
    ''', (None, "sms", message, datetime.now().isoformat(), "sent"))
    conn.commit()
    conn.close()
    
    return True

def send_whatsapp(phone_number, message):
    """Send WhatsApp notification (placeholder - replace with actual WhatsApp API)"""
    print(f"💬 WhatsApp to {phone_number}: {message}")
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO notifications (customer_id, type, message, sent_at, status)
        VALUES (?, ?, ?, ?, ?)
    ''', (None, "whatsapp", message, datetime.now().isoformat(), "sent"))
    conn.commit()
    conn.close()
    
    return True

def send_at_risk_alert(customer):
    """Send alert for at-risk customer"""
    message = f"⚠️ ALERT: {customer['customer_name']} is at risk! Health score: {customer['health_score']}%. Please reach out immediately."
    send_sms(ADMIN_PHONE, message)
    return True

def send_feedback_confirmation(customer_phone, customer_name, sentiment, score):
    """Send feedback confirmation to customer"""
    if sentiment == "positive":
        message = f"🙏 Thank you {customer_name}! We appreciate your positive feedback! 😊"
    elif sentiment == "negative":
        message = f"🙏 Thank you for your feedback {customer_name}. Our team will contact you within 24 hours to resolve your concerns. 📞"
    else:
        message = f"🙏 Thank you for your feedback {customer_name}! We value your input. 📝"
    
    send_whatsapp(customer_phone, message)
    return True

# ===== ADVANCED AI PREDICTIONS =====

def predict_churn_probability(customer_id):
    """AI predicts probability of customer churning (0-100%)"""
    customer = get_customer_by_id(customer_id)
    if not customer:
        return None
    
    interactions = get_customer_interactions(customer_id)
    
    risk_score = 0
    
    if customer['total_purchases'] == 0:
        risk_score += 30
    elif customer['total_purchases'] < 100:
        risk_score += 20
    elif customer['total_purchases'] < 500:
        risk_score += 10
    
    if customer['last_purchase_date']:
        last_purchase = datetime.fromisoformat(customer['last_purchase_date'])
        days_since = (datetime.now() - last_purchase).days
        if days_since > 90:
            risk_score += 25
        elif days_since > 60:
            risk_score += 15
        elif days_since > 30:
            risk_score += 10
    else:
        risk_score += 25
    
    if interactions:
        negative_count = sum(1 for i in interactions if i['sentiment'] == 'negative')
        if negative_count > 0:
            risk_score += min(25, negative_count * 8)
    
    health_score = calculate_customer_health_score(customer_id)
    if health_score < 40:
        risk_score += 20
    elif health_score < 70:
        risk_score += 10
    
    return min(100, risk_score)

def predict_next_purchase_date(customer_id):
    """Predict when customer will likely purchase again"""
    customer = get_customer_by_id(customer_id)
    if not customer or customer['total_orders'] == 0:
        return "No purchase history"
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT purchase_date FROM purchases 
        WHERE customer_id = ? 
        ORDER BY purchase_date DESC 
        LIMIT 5
    ''', (customer_id,))
    purchases = cursor.fetchall()
    conn.close()
    
    if not purchases:
        return "No purchase history"
    
    dates = [datetime.fromisoformat(p[0]) for p in purchases]
    if len(dates) >= 2:
        avg_days = sum((dates[i-1] - dates[i]).days for i in range(1, len(dates))) / (len(dates) - 1)
        next_date = dates[0] + timedelta(days=int(avg_days))
        
        health_score = calculate_customer_health_score(customer_id)
        if health_score < 50:
            next_date += timedelta(days=30)
        elif health_score > 80:
            next_date -= timedelta(days=7)
        
        return next_date.strftime('%Y-%m-%d')
    
    return "Insufficient data"

def get_product_recommendations(customer_id, limit=3):
    """AI recommends products based on purchase history"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT p.category, COUNT(*) as count
        FROM purchases pu
        JOIN products p ON pu.product_id = p.id
        WHERE pu.customer_id = ?
        GROUP BY p.category
        ORDER BY count DESC
    ''', (customer_id,))
    categories = cursor.fetchall()
    
    if not categories:
        cursor.execute('''
            SELECT id, name, category, price 
            FROM products 
            ORDER BY id 
            LIMIT ?
        ''', (limit,))
    else:
        favorite_category = categories[0][0]
        cursor.execute('''
            SELECT id, name, category, price 
            FROM products 
            WHERE category = ? AND id NOT IN (
                SELECT product_id FROM purchases WHERE customer_id = ?
            )
            LIMIT ?
        ''', (favorite_category, customer_id, limit))
        
        if cursor.rowcount == 0:
            cursor.execute('''
                SELECT id, name, category, price 
                FROM products 
                LIMIT ?
            ''', (limit,))
    
    recommendations = cursor.fetchall()
    conn.close()
    
    return [{
        "id": r[0],
        "name": r[1],
        "category": r[2],
        "price": r[3]
    } for r in recommendations]

def calculate_customer_lifetime_value(customer_id):
    """Predict Customer Lifetime Value (CLV)"""
    customer = get_customer_by_id(customer_id)
    if not customer:
        return 0
    
    current_value = customer['total_purchases']
    health_score = calculate_customer_health_score(customer_id)
    
    if health_score >= 80:
        multiplier = 3.0
    elif health_score >= 60:
        multiplier = 2.0
    elif health_score >= 40:
        multiplier = 1.0
    else:
        multiplier = 0.5
    
    if health_score >= 80:
        years = 5
    elif health_score >= 60:
        years = 3
    elif health_score >= 40:
        years = 2
    else:
        years = 1
    
    predicted_clv = current_value * multiplier * years
    return round(predicted_clv, 2)

def get_all_predictions():
    """Get AI predictions for all customers"""
    customers = get_all_customers()
    predictions = []
    
    for customer in customers:
        predictions.append({
            "customer_id": customer['id'],
            "customer_name": customer['name'],
            "churn_probability": predict_churn_probability(customer['id']),
            "next_purchase_date": predict_next_purchase_date(customer['id']),
            "lifetime_value": calculate_customer_lifetime_value(customer['id']),
            "health_score": calculate_customer_health_score(customer['id'])
        })
    
    return predictions

# ===== USER MANAGEMENT FUNCTIONS =====

def get_user_by_username(username):
    """Get user by username"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ? AND is_active = 1", (username,))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return {
            "id": user[0],
            "username": user[1],
            "email": user[2],
            "password_hash": user[3],
            "full_name": user[4],
            "role": user[5],
            "is_active": user[6],
            "created_at": user[7],
            "last_login": user[8]
        }
    return None

def get_user_by_id(user_id):
    """Get user by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email, full_name, role, is_active FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return {
            "id": user[0],
            "username": user[1],
            "email": user[2],
            "full_name": user[3],
            "role": user[4],
            "is_active": user[5]
        }
    return None

def update_last_login(user_id):
    """Update user's last login time"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET last_login = ? WHERE id = ?", (datetime.now().isoformat(), user_id))
    conn.commit()
    conn.close()

def log_activity(user_id, user_name, action, entity_type=None, entity_id=None, details=None, ip_address=None):
    """Log user activity"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO activity_logs (user_id, user_name, action, entity_type, entity_id, details, ip_address, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, user_name, action, entity_type, entity_id, details, ip_address, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_activity_logs(limit=100, user_id=None):
    """Get activity logs"""
    conn = get_connection()
    cursor = conn.cursor()
    
    if user_id:
        cursor.execute('''
            SELECT * FROM activity_logs 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (user_id, limit))
    else:
        cursor.execute('''
            SELECT * FROM activity_logs 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (limit,))
    
    logs = cursor.fetchall()
    conn.close()
    
    return [{
        "id": l[0],
        "user_id": l[1],
        "user_name": l[2],
        "action": l[3],
        "entity_type": l[4],
        "entity_id": l[5],
        "details": l[6],
        "ip_address": l[7],
        "created_at": l[8]
    } for l in logs]

def get_all_users():
    """Get all users"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email, full_name, role, is_active, created_at, last_login FROM users")
    users = cursor.fetchall()
    conn.close()
    
    return [{
        "id": u[0],
        "username": u[1],
        "email": u[2],
        "full_name": u[3],
        "role": u[4],
        "is_active": u[5],
        "created_at": u[6],
        "last_login": u[7]
    } for u in users]

def create_user(username, email, password, full_name, role):
    """Create new user"""
    password_hash = hash_password(password)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO users (username, email, password_hash, full_name, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (username, email, password_hash, full_name, role, 1, datetime.now().isoformat()))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return get_user_by_id(user_id)
    except sqlite3.IntegrityError:
        conn.close()
        return None

def update_user(user_id, full_name, email, role, is_active):
    """Update user"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE users 
        SET full_name = ?, email = ?, role = ?, is_active = ?
        WHERE id = ?
    ''', (full_name, email, role, is_active, user_id))
    conn.commit()
    conn.close()
    return get_user_by_id(user_id)

def delete_user(user_id):
    """Delete user (soft delete)"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_active = 0 WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return True

# ===== INITIALIZATION =====

if __name__ == "__main__":
    create_tables()
    insert_sample_data()
    create_default_admin()
    print("\n✅ Database initialized successfully!")
    
    customers = get_all_customers()
    print(f"\n📋 Customers in database: {len(customers)}")
    for c in customers:
        print(f"  - {c['name']} ({c['email']})")
    
    users = get_all_users()
    print(f"\n👥 Users in database: {len(users)}")
    for u in users:
        print(f"  - {u['username']} ({u['role']})")
    
    print("\n🤖 AI Health Scores:")
    health_data = get_all_customer_health()
    for h in health_data:
        print(f"  - {h['customer_name']}: {h['health_score']}% ({h['status']})")