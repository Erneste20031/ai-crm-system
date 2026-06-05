# ============================================
# AI CRM SYSTEM - FASTAPI BACKEND (COMPLETE)
# ============================================

from fastapi import FastAPI, HTTPException, Request, Depends, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
from jose import JWTError, jwt
import hashlib
import secrets
import re
import database

# Create FastAPI app
app = FastAPI(
    title="AI CRM System",
    description="Customer Relationship Management with AI Features",
    version="2.0.0"
)

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3002",
        "http://localhost:3003",
        "http://localhost:3004",
        "http://localhost:3005",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:3002",
        "http://127.0.0.1:3003",
        "http://127.0.0.1:3004",
        "http://127.0.0.1:3005"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== JWT CONFIGURATION =====
SECRET_KEY = "your-secret-key-change-this-in-production-2024"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480

# Security
security = HTTPBearer()

# ===== PASSWORD HELPER FUNCTIONS =====

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        salt, stored_hash = hashed_password.split(':')
        hash_obj = hashlib.sha256((plain_password + salt).encode())
        return hash_obj.hexdigest() == stored_hash
    except:
        return False

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication")
        user = database.get_user_by_id(int(user_id))
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication")

def check_permission(user_role: str, required_permission: str) -> bool:
    permissions = {
        "admin": ["view_customers", "edit_customers", "delete_customers", "view_reports", "manage_users", "view_logs", "add_interactions"],
        "manager": ["view_customers", "edit_customers", "view_reports", "add_interactions"],
        "agent": ["view_customers", "add_interactions"],
        "customer": ["view_own_data", "submit_feedback"]
    }
    return required_permission in permissions.get(user_role, [])

# ===== DATA MODELS =====

class CustomerCreate(BaseModel):
    name: str
    email: str
    phone: str
    address: str

class CustomerUpdate(BaseModel):
    name: str
    email: str
    phone: str
    address: str
    status: str

class InteractionCreate(BaseModel):
    customer_id: int
    interaction_type: str
    message: str

class UserLogin(BaseModel):
    username: str
    password: str

class CustomerRegister(BaseModel):
    name: str
    email: str
    password: str
    phone: str = ""

class CustomerFeedback(BaseModel):
    message: str
    rating: Optional[int] = None

class PurchaseCreate(BaseModel):
    customer_id: int
    product_id: int
    quantity: int
    amount: float

# ===== API ENDPOINTS =====

@app.get("/")
def root():
    return {"message": "AI CRM System API", "version": "2.0.0", "status": "running"}

# ===== AUTHENTICATION ENDPOINTS =====

@app.post("/api/auth/login")
async def login(login_data: UserLogin, request: Request):
    user = database.get_user_by_username(login_data.username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not verify_password(login_data.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    database.update_last_login(user['id'])
    access_token = create_access_token(data={"sub": str(user['id']), "role": user['role']})
    
    client_ip = request.client.host if request.client else "unknown"
    database.log_activity(user['id'], user['username'], "LOGIN", None, None, f"Logged in from {client_ip}", client_ip)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user['id'],
            "username": user['username'],
            "full_name": user['full_name'],
            "email": user['email'],
            "role": user['role']
        }
    }

@app.get("/api/auth/me")
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user['id'],
        "username": current_user['username'],
        "full_name": current_user['full_name'],
        "email": current_user['email'],
        "role": current_user['role']
    }

# ===== CUSTOMER PORTAL ENDPOINTS =====

@app.post("/api/customer/register")
async def customer_register(register_data: CustomerRegister):
    existing = database.get_customer_by_email(register_data.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    customer = database.add_customer(register_data.name, register_data.email, register_data.phone, "")
    if not customer:
        raise HTTPException(status_code=400, detail="Failed to create customer")
    
    success = database.create_customer_user(customer['id'], register_data.password)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to create login")
    
    return {"message": "Customer registered successfully", "customer_id": customer['id']}

@app.post("/api/customer/feedback")
async def submit_feedback(feedback: CustomerFeedback, current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'customer':
        raise HTTPException(status_code=403, detail="Customer access required")
    
    customer = database.get_customer_by_email(current_user['email'])
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    result = database.add_customer_feedback(customer['id'], feedback.message, feedback.rating)
    ai_response = database.get_ai_response_for_feedback(result['sentiment'], result['score'])
    
    database.log_activity(current_user['id'], current_user['username'], "SUBMIT_FEEDBACK", "customer", customer['id'], feedback.message[:50])
    
    return {
        "sentiment": result['sentiment'],
        "sentiment_score": result['score'],
        "ai_response": ai_response,
        "feedback_id": result['id']
    }

@app.get("/api/customer/my-health")
async def get_my_health(current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'customer':
        raise HTTPException(status_code=403, detail="Customer access required")
    
    customer = database.get_customer_by_email(current_user['email'])
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    health_score = database.calculate_customer_health_score(customer['id'])
    feedback_history = database.get_customer_feedback(customer['id'])
    
    return {
        "customer_name": customer['name'],
        "health_score": health_score,
        "total_purchases": customer['total_purchases'],
        "total_orders": customer['total_orders'],
        "feedback_count": len(feedback_history),
        "recent_feedback": feedback_history[:5]
    }

@app.get("/api/customer/my-feedback")
async def get_my_feedback(current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'customer':
        raise HTTPException(status_code=403, detail="Customer access required")
    
    customer = database.get_customer_by_email(current_user['email'])
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    return database.get_customer_feedback(customer['id'])

# ===== CUSTOMER ENDPOINTS (Admin/Manager) =====

@app.get("/api/customers")
async def get_all_customers(current_user: dict = Depends(get_current_user)):
    if not check_permission(current_user['role'], "view_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return database.get_all_customers()

@app.get("/api/customers/{customer_id}")
async def get_customer(customer_id: int, current_user: dict = Depends(get_current_user)):
    if not check_permission(current_user['role'], "view_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    customer = database.get_customer_by_id(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer

@app.post("/api/customers")
async def create_customer(customer: CustomerCreate, current_user: dict = Depends(get_current_user)):
    if not check_permission(current_user['role'], "edit_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    new_customer = database.add_customer(customer.name, customer.email, customer.phone, customer.address)
    database.log_activity(current_user['id'], current_user['username'], "CREATE_CUSTOMER", "customer", new_customer['id'], f"Created customer: {customer.name}")
    return new_customer

@app.put("/api/customers/{customer_id}")
async def update_customer(customer_id: int, customer: CustomerUpdate, current_user: dict = Depends(get_current_user)):
    if not check_permission(current_user['role'], "edit_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    existing = database.get_customer_by_id(customer_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    database.log_activity(current_user['id'], current_user['username'], "UPDATE_CUSTOMER", "customer", customer_id, f"Updated customer: {customer.name}")
    return database.update_customer(customer_id, customer.name, customer.email, customer.phone, customer.address, customer.status)

@app.delete("/api/customers/{customer_id}")
async def delete_customer(customer_id: int, current_user: dict = Depends(get_current_user)):
    if not check_permission(current_user['role'], "delete_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    existing = database.get_customer_by_id(customer_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    database.delete_customer(customer_id)
    database.log_activity(current_user['id'], current_user['username'], "DELETE_CUSTOMER", "customer", customer_id, f"Deleted customer: {existing['name']}")
    return {"message": "Customer deleted successfully"}

@app.get("/api/customers/search/{term}")
async def search_customers(term: str, current_user: dict = Depends(get_current_user)):
    if not check_permission(current_user['role'], "view_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return database.search_customers(term)

# ===== PRODUCTS ENDPOINTS =====

@app.get("/api/products")
async def get_all_products(current_user: dict = Depends(get_current_user)):
    """Get all products"""
    if not check_permission(current_user['role'], "view_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, category, price FROM products")
    products = cursor.fetchall()
    conn.close()
    
    return [{
        "id": p[0],
        "name": p[1],
        "category": p[2],
        "price": p[3]
    } for p in products]

# ===== PURCHASE ENDPOINTS =====

@app.post("/api/purchases")
async def add_purchase(purchase: PurchaseCreate, current_user: dict = Depends(get_current_user)):
    """Add a purchase for a customer"""
    if not check_permission(current_user['role'], "edit_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    # Get customer
    customer = database.get_customer_by_id(purchase.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    # Update customer stats
    new_total = customer['total_purchases'] + purchase.amount
    new_orders = customer['total_orders'] + 1
    
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE customers 
        SET total_purchases = ?, total_orders = ?, last_purchase_date = ?
        WHERE id = ?
    ''', (new_total, new_orders, datetime.now().isoformat(), purchase.customer_id))
    
    # Add purchase record
    cursor.execute('''
        INSERT INTO purchases (customer_id, product_id, quantity, amount, purchase_date)
        VALUES (?, ?, ?, ?, ?)
    ''', (purchase.customer_id, purchase.product_id, purchase.quantity, purchase.amount, datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    
    # Log activity
    database.log_activity(current_user['id'], current_user['username'], "ADD_PURCHASE", "customer", purchase.customer_id, f"Added ${purchase.amount} purchase")
    
    return {
        "message": "Purchase added successfully",
        "new_total_purchases": new_total,
        "new_total_orders": new_orders
    }

@app.get("/api/purchases/{customer_id}")
async def get_customer_purchases(customer_id: int, current_user: dict = Depends(get_current_user)):
    """Get purchase history for a customer"""
    if not check_permission(current_user['role'], "view_customers"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT p.*, pr.name as product_name
        FROM purchases p
        JOIN products pr ON p.product_id = pr.id
        WHERE p.customer_id = ?
        ORDER BY p.purchase_date DESC
    ''', (customer_id,))
    purchases = cursor.fetchall()
    conn.close()
    
    return [{
        "id": row[0],
        "product_name": row[7],
        "quantity": row[3],
        "amount": row[4],
        "purchase_date": row[5]
    } for row in purchases]

# ===== DASHBOARD ENDPOINT =====

@app.get("/api/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    if not check_permission(current_user['role'], "view_reports"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    customers = database.get_all_customers()
    
    total_customers = len(customers)
    active_customers = sum(1 for c in customers if c['status'] == 'active')
    total_revenue = sum(c['total_purchases'] for c in customers)
    total_orders = sum(c['total_orders'] for c in customers)
    
    return {
        "total_customers": total_customers,
        "active_customers": active_customers,
        "inactive_customers": total_customers - active_customers,
        "total_revenue": round(total_revenue, 2),
        "total_orders": total_orders,
        "average_order_value": round(total_revenue / total_orders if total_orders > 0 else 0, 2)
    }

# ===== AI FEATURES ENDPOINTS =====

@app.post("/api/interactions")
async def add_interaction(interaction: InteractionCreate, current_user: dict = Depends(get_current_user)):
    if not check_permission(current_user['role'], "add_interactions"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    result = database.add_interaction(interaction.customer_id, interaction.interaction_type, interaction.message)
    database.log_activity(current_user['id'], current_user['username'], "ADD_INTERACTION", "customer", interaction.customer_id, f"Added {interaction.interaction_type}")
    return result

@app.get("/api/ai/health-summary")
async def get_health_summary(current_user: dict = Depends(get_current_user)):
    return database.get_all_customer_health()

@app.get("/api/ai/sentiment-summary")
async def get_sentiment_summary(current_user: dict = Depends(get_current_user)):
    return database.get_sentiment_summary()

@app.get("/api/ai/insights")
async def get_ai_insights(current_user: dict = Depends(get_current_user)):
    return database.get_ai_insights()

@app.get("/api/notifications/at-risk")
async def get_at_risk_notifications(current_user: dict = Depends(get_current_user)):
    health_data = database.get_all_customer_health()
    at_risk = [c for c in health_data if c['status'] != "Healthy"]
    
    return [{
        "customer_id": c['customer_id'],
        "customer_name": c['customer_name'],
        "health_score": c['health_score'],
        "status": c['status'],
        "suggested_action": "Contact customer to improve relationship"
    } for c in at_risk]

@app.get("/api/reports/customer-segments")
async def get_customer_segments(current_user: dict = Depends(get_current_user)):
    health_data = database.get_all_customer_health()
    
    return {
        "healthy_count": len([c for c in health_data if c['health_score'] >= 70]),
        "at_risk_count": len([c for c in health_data if 40 <= c['health_score'] < 70]),
        "critical_count": len([c for c in health_data if c['health_score'] < 40]),
        "healthy_revenue": sum(c['total_purchases'] for c in health_data if c['health_score'] >= 70),
        "at_risk_revenue": sum(c['total_purchases'] for c in health_data if 40 <= c['health_score'] < 70),
        "critical_revenue": sum(c['total_purchases'] for c in health_data if c['health_score'] < 40)
    }

@app.post("/api/reports/export")
async def export_ai_report(current_user: dict = Depends(get_current_user)):
    import os
    
    health_data = database.get_all_customer_health()
    insights = database.get_ai_insights()
    
    os.makedirs("reports", exist_ok=True)
    filename = f"reports/ai_crm_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("="*60 + "\n")
        f.write("AI CRM SYSTEM REPORT\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Generated by: {current_user['username']} ({current_user['role']})\n")
        f.write("="*60 + "\n\n")
        
        f.write("CUSTOMER HEALTH SUMMARY\n")
        f.write("-"*40 + "\n")
        for customer in health_data:
            f.write(f"  {customer['customer_name']}: {customer['health_score']}% ({customer['status']})\n")
        
        f.write("\nAI INSIGHTS\n")
        f.write("-"*40 + "\n")
        for insight in insights:
            f.write(f"  {insight['title']}: {insight['message']}\n")
    
    return {"filename": filename, "message": "Report exported"}

# ===== SMS / WHATSAPP NOTIFICATIONS ENDPOINTS =====

@app.post("/api/notifications/send-sms")
async def send_sms_notification(phone: str, message: str, current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'admin':
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = database.send_sms(phone, message)
    return {"success": result, "message": "SMS sent"}

@app.post("/api/notifications/send-whatsapp")
async def send_whatsapp_notification(phone: str, message: str, current_user: dict = Depends(get_current_user)):
    if current_user['role'] != 'admin':
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = database.send_whatsapp(phone, message)
    return {"success": result, "message": "WhatsApp message sent"}

@app.get("/api/notifications/at-risk-alerts")
async def get_at_risk_alerts(current_user: dict = Depends(get_current_user)):
    health_data = database.get_all_customer_health()
    at_risk = [c for c in health_data if c['status'] != "Healthy"]
    
    alerts_sent = []
    for customer in at_risk:
        database.send_at_risk_alert(customer)
        alerts_sent.append(customer['customer_name'])
    
    return {"alerts_sent": alerts_sent, "count": len(alerts_sent)}

# ===== ADVANCED AI PREDICTIONS ENDPOINTS =====

@app.get("/api/ai/predictions/{customer_id}")
async def get_customer_predictions(customer_id: int, current_user: dict = Depends(get_current_user)):
    predictions = {
        "churn_probability": database.predict_churn_probability(customer_id),
        "next_purchase_date": database.predict_next_purchase_date(customer_id),
        "recommendations": database.get_product_recommendations(customer_id),
        "lifetime_value": database.calculate_customer_lifetime_value(customer_id)
    }
    return predictions

@app.get("/api/ai/all-predictions")
async def get_all_predictions(current_user: dict = Depends(get_current_user)):
    return database.get_all_predictions()

@app.get("/api/ai/high-risk-customers")
async def get_high_risk_customers(current_user: dict = Depends(get_current_user)):
    all_predictions = database.get_all_predictions()
    high_risk = [p for p in all_predictions if p['churn_probability'] > 70]
    return sorted(high_risk, key=lambda x: x['churn_probability'], reverse=True)

# ===== RUN SERVER =====
if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*60)
    print("🤖 AI CRM SYSTEM - BACKEND SERVER")
    print("="*60)
    print("\n📋 API Documentation: http://127.0.0.1:8000/docs")
    print("\n👥 Default Users:")
    print("   Admin: admin / admin123")
    print("   Manager: manager / manager123")
    print("   Agent: agent / agent123")
    print("\n👤 Customer Portal:")
    print("   Register at: POST /api/customer/register")
    print("\n📱 SMS/WhatsApp Notifications: Enabled")
    print("🤖 Advanced AI Predictions: Enabled")
    print("💰 Purchase Tracking: Enabled")
    print("\n⚠️  Press CTRL+C to stop the server")
    print("="*60 + "\n")
    
    uvicorn.run(app, host="127.0.0.1", port=8000)