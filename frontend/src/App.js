import React, { useState, useEffect } from 'react';
import './App.css';
import Login from './Login';
import CustomerLogin from './CustomerLogin';
import CustomerRegister from './CustomerRegister';
import CustomerDashboard from './CustomerDashboard';
import CustomerForm from './CustomerForm';
import AdvancedAIDashboard from './AdvancedAIDashboard';
import AIPredictions from './AIPredictions';
import axios from 'axios';
import { getCustomers, deleteCustomer, searchCustomers, getDashboardStats, addInteraction } from './api';

const API_URL = 'http://127.0.0.1:8000';

function App() {
    // Authentication state
    const [isAuthenticated, setIsAuthenticated] = useState(false);
    const [currentUser, setCurrentUser] = useState(null);
    const [portal, setPortal] = useState('admin');
    const [showCustomerRegister, setShowCustomerRegister] = useState(false);
    const [isLoading, setIsLoading] = useState(true);
    
    // Customer data state
    const [customers, setCustomers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [searchTerm, setSearchTerm] = useState('');
    const [showForm, setShowForm] = useState(false);
    const [editingCustomer, setEditingCustomer] = useState(null);
    const [activeTab, setActiveTab] = useState('customers');
    const [stats, setStats] = useState({
        total_customers: 0,
        active_customers: 0,
        total_revenue: 0
    });
    
    // Purchase modal state
    const [showPurchaseModal, setShowPurchaseModal] = useState(false);
    const [selectedCustomerForPurchase, setSelectedCustomerForPurchase] = useState(null);
    const [purchaseAmount, setPurchaseAmount] = useState('');
    const [products, setProducts] = useState([]);

    // Check for existing session on load
    useEffect(() => {
        const token = localStorage.getItem('access_token');
        const user = localStorage.getItem('user');
        if (token && user) {
            const parsedUser = JSON.parse(user);
            setIsAuthenticated(true);
            setCurrentUser(parsedUser);
            if (parsedUser.role === 'customer') {
                setPortal('customer');
            } else {
                setPortal('admin');
                loadProducts();
            }
        }
        setIsLoading(false);
    }, []);

    // Load data when authenticated as admin
    useEffect(() => {
        if (isAuthenticated && portal === 'admin' && currentUser?.role !== 'customer') {
            loadCustomers();
            loadStats();
            loadProducts();
        }
    }, [isAuthenticated, portal]);

    const loadCustomers = async () => {
        try {
            setLoading(true);
            const response = await getCustomers();
            setCustomers(response.data);
        } catch (error) {
            console.error('Error loading customers:', error);
            if (error.response?.status === 401) {
                handleLogout();
            }
        } finally {
            setLoading(false);
        }
    };

    const loadStats = async () => {
        try {
            const response = await getDashboardStats();
            setStats(response.data);
        } catch (error) {
            console.error('Error loading stats:', error);
        }
    };

    const loadProducts = async () => {
        try {
            const token = localStorage.getItem('access_token');
            const response = await axios.get(`${API_URL}/api/products`, {
                headers: { Authorization: `Bearer ${token}` }
            });
            setProducts(response.data);
        } catch (error) {
            console.error('Error loading products:', error);
        }
    };

    const handleSearch = async () => {
        if (searchTerm.trim() === '') {
            loadCustomers();
        } else {
            try {
                setLoading(true);
                const response = await searchCustomers(searchTerm);
                setCustomers(response.data);
            } catch (error) {
                console.error('Error searching:', error);
            } finally {
                setLoading(false);
            }
        }
    };

    const handleDelete = async (id, name) => {
        if (window.confirm(`Are you sure you want to delete ${name}?`)) {
            try {
                await deleteCustomer(id);
                loadCustomers();
                loadStats();
                alert('Customer deleted successfully!');
            } catch (error) {
                console.error('Error deleting:', error);
                alert('Failed to delete customer');
            }
        }
    };

    const handleAddFeedback = async (customerId, customerName, message) => {
        if (!message || !message.trim()) {
            alert('Please enter feedback message');
            return;
        }

        try {
            const response = await addInteraction(customerId, 'feedback', message);
            alert(`🤖 AI Analysis: ${response.data.sentiment.toUpperCase()} (Score: ${response.data.score})\n\nFeedback saved successfully!`);
            loadCustomers();
            loadStats();
        } catch (error) {
            console.error('Error adding feedback:', error);
            alert('Failed to add feedback. Make sure backend is running.');
        }
    };

    const handleAddPurchase = async () => {
        if (!purchaseAmount || purchaseAmount <= 0) {
            alert('Please enter a valid amount');
            return;
        }

        try {
            const token = localStorage.getItem('access_token');
            await axios.post(`${API_URL}/api/purchases`, {
                customer_id: selectedCustomerForPurchase.id,
                product_id: products[0]?.id || 1,
                quantity: 1,
                amount: parseFloat(purchaseAmount)
            }, {
                headers: { Authorization: `Bearer ${token}` }
            });
            
            alert(`✅ Purchase of $${purchaseAmount} added for ${selectedCustomerForPurchase.name}`);
            setShowPurchaseModal(false);
            setPurchaseAmount('');
            setSelectedCustomerForPurchase(null);
            loadCustomers();
            loadStats();
        } catch (error) {
            console.error('Error adding purchase:', error);
            alert('Failed to add purchase');
        }
    };

    const handleFormSuccess = () => {
        setShowForm(false);
        setEditingCustomer(null);
        loadCustomers();
        loadStats();
    };

    const handleAdminLogin = (user) => {
        setIsAuthenticated(true);
        setCurrentUser(user);
        setPortal('admin');
        loadProducts();
    };

    const handleCustomerLogin = (user) => {
        setIsAuthenticated(true);
        setCurrentUser(user);
        setPortal('customer');
    };

    const handleLogout = () => {
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');
        setIsAuthenticated(false);
        setCurrentUser(null);
        setPortal('admin');
        setShowCustomerRegister(false);
    };

    // Show loading state
    if (isLoading) {
        return <div className="loading-screen">Loading...</div>;
    }

    // Customer Portal Views - Check if user is customer and authenticated
    if (isAuthenticated && currentUser?.role === 'customer') {
        return <CustomerDashboard onLogout={handleLogout} />;
    }

    // Customer not authenticated - show login/register with switch to employee portal
    if (!isAuthenticated && portal === 'customer') {
        if (showCustomerRegister) {
            return <CustomerRegister onSwitchToLogin={() => setShowCustomerRegister(false)} />;
        }
        return <CustomerLogin 
            onLogin={handleCustomerLogin} 
            onSwitchToRegister={() => setShowCustomerRegister(true)}
            onSwitchToEmployeePortal={() => setPortal('admin')}
        />;
    }

    // Admin/Employee Portal - not authenticated with switch to customer portal
    if (!isAuthenticated && portal === 'admin') {
        return <Login 
            onLogin={handleAdminLogin} 
            onSwitchToCustomerPortal={() => setPortal('customer')}
        />;
    }

    // Portal selection screen (first time, no selection)
    if (!isAuthenticated) {
        return (
            <div className="portal-selection">
                <div className="portal-card">
                    <h1>🤖 AI CRM SYSTEM</h1>
                    <p>Select your portal to continue</p>
                    <div className="portal-buttons">
                        <button onClick={() => setPortal('admin')} className="portal-btn admin">
                            👨‍💼 Employee Portal
                        </button>
                        <button onClick={() => setPortal('customer')} className="portal-btn customer">
                            👤 Customer Portal
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    // Admin Dashboard (authenticated admin) - NO SWITCH BUTTON
    return (
        <div className="App">
            <header className="header">
                <div className="header-top">
                    <div>
                        <h1>🤖 AI CRM SYSTEM</h1>
                        <p>Customer Relationship Management with AI Features</p>
                    </div>
                    <div className="header-actions">
                        <div className="user-info">
                            <span>👤 {currentUser?.full_name} ({currentUser?.role})</span>
                            <button onClick={handleLogout} className="logout-btn">Logout</button>
                        </div>
                    </div>
                </div>
            </header>

            <div className="tabs">
                <button 
                    className={`tab ${activeTab === 'customers' ? 'active' : ''}`}
                    onClick={() => setActiveTab('customers')}
                >
                    📋 Customers
                </button>
                <button 
                    className={`tab ${activeTab === 'ai' ? 'active' : ''}`}
                    onClick={() => setActiveTab('ai')}
                >
                    🤖 AI Dashboard
                </button>
                <button 
                    className={`tab ${activeTab === 'predictions' ? 'active' : ''}`}
                    onClick={() => setActiveTab('predictions')}
                >
                    🔮 AI Predictions
                </button>
            </div>

            {activeTab === 'customers' ? (
                <>
                    <div className="stats-container">
                        <div className="stat-card">
                            <h3>Total Customers</h3>
                            <p className="stat-number">{stats.total_customers}</p>
                        </div>
                        <div className="stat-card">
                            <h3>Active Customers</h3>
                            <p className="stat-number">{stats.active_customers}</p>
                        </div>
                        <div className="stat-card">
                            <h3>Total Revenue</h3>
                            <p className="stat-number">${stats.total_revenue.toLocaleString()}</p>
                        </div>
                    </div>

                    <div className="controls">
                        <div className="search-box">
                            <input
                                type="text"
                                placeholder="Search by name or email..."
                                value={searchTerm}
                                onChange={(e) => setSearchTerm(e.target.value)}
                                onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
                            />
                            <button onClick={handleSearch}>🔍 Search</button>
                            <button onClick={() => {
                                setSearchTerm('');
                                loadCustomers();
                            }}>Clear</button>
                        </div>
                        <button className="btn-add" onClick={() => setShowForm(true)}>
                            + Add New Customer
                        </button>
                    </div>

                    {showForm && (
                        <CustomerForm
                            onClose={() => {
                                setShowForm(false);
                                setEditingCustomer(null);
                            }}
                            onSuccess={handleFormSuccess}
                            customer={editingCustomer}
                        />
                    )}

                    <div className="customers-table">
                        <table>
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>Name</th>
                                    <th>Email</th>
                                    <th>Phone</th>
                                    <th>Total Purchases</th>
                                    <th>Orders</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {loading ? (
                                    <tr>
                                        <td colSpan="8" style={{ textAlign: 'center' }}>Loading...</td>
                                    </tr>
                                ) : customers.length === 0 ? (
                                    <tr>
                                        <td colSpan="8" style={{ textAlign: 'center' }}>No customers found</td>
                                    </tr>
                                ) : (
                                    customers.map((customer) => (
                                        <tr key={customer.id}>
                                            <td>{customer.id}</td>
                                            <td>{customer.name}</td>
                                            <td>{customer.email}</td>
                                            <td>{customer.phone}</td>
                                            <td>${customer.total_purchases?.toLocaleString() || 0}</td>
                                            <td>{customer.total_orders || 0}</td>
                                            <td>
                                                <span className={`status ${customer.status}`}>
                                                    {customer.status}
                                                </span>
                                            </td>
                                            <td className="actions">
                                                <button
                                                    className="btn-edit"
                                                    onClick={() => {
                                                        setEditingCustomer(customer);
                                                        setShowForm(true);
                                                    }}
                                                >
                                                    Edit
                                                </button>
                                                <button
                                                    className="btn-delete"
                                                    onClick={() => handleDelete(customer.id, customer.name)}
                                                >
                                                    Delete
                                                </button>
                                                <button
                                                    className="btn-feedback"
                                                    onClick={() => {
                                                        const feedback = prompt(`Enter feedback for ${customer.name}:`);
                                                        if (feedback && feedback.trim()) {
                                                            handleAddFeedback(customer.id, customer.name, feedback);
                                                        }
                                                    }}
                                                >
                                                    📝 Feedback
                                                </button>
                                                <button
                                                    className="btn-purchase"
                                                    onClick={() => {
                                                        setSelectedCustomerForPurchase(customer);
                                                        setShowPurchaseModal(true);
                                                    }}
                                                >
                                                    💰 Add Purchase
                                                </button>
                                            </td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>
                </>
            ) : activeTab === 'ai' ? (
                <AdvancedAIDashboard />
            ) : (
                <AIPredictions />
            )}

            {/* Purchase Modal */}
            {showPurchaseModal && selectedCustomerForPurchase && (
                <div className="modal-overlay" onClick={() => setShowPurchaseModal(false)}>
                    <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                        <h3>💰 Add Purchase for {selectedCustomerForPurchase.name}</h3>
                        <div className="form-group">
                            <label>Purchase Amount ($)</label>
                            <input
                                type="number"
                                step="0.01"
                                value={purchaseAmount}
                                onChange={(e) => setPurchaseAmount(e.target.value)}
                                placeholder="Enter amount"
                                autoFocus
                            />
                        </div>
                        <div className="form-buttons">
                            <button onClick={() => setShowPurchaseModal(false)}>Cancel</button>
                            <button onClick={handleAddPurchase}>Add Purchase</button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default App;