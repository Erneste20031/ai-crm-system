import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000';

// Create axios instance
const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Add token to requests
api.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('access_token');
        if (token) {
            config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
);

// Handle 401 responses
api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (error.response?.status === 401) {
            localStorage.removeItem('access_token');
            localStorage.removeItem('user');
            window.location.href = '/';
        }
        return Promise.reject(error);
    }
);

// ===== AUTH APIs =====
export const login = (username, password) => 
    api.post('/api/auth/login', { username, password });

// ===== CUSTOMER APIs =====
export const getCustomers = () => 
    api.get('/api/customers');

export const getCustomer = (id) => 
    api.get(`/api/customers/${id}`);

export const createCustomer = (customerData) => 
    api.post('/api/customers', {
        name: customerData.name,
        email: customerData.email,
        phone: customerData.phone,
        address: customerData.address
    });

export const updateCustomer = (id, customerData) => 
    api.put(`/api/customers/${id}`, {
        name: customerData.name,
        email: customerData.email,
        phone: customerData.phone,
        address: customerData.address,
        status: customerData.status
    });

export const deleteCustomer = (id) => 
    api.delete(`/api/customers/${id}`);

export const searchCustomers = (term) => 
    api.get(`/api/customers/search/${term}`);

export const getDashboardStats = () => 
    api.get('/api/dashboard/stats');

// ===== AI APIs =====
export const addInteraction = (customerId, type, message) => 
    api.post('/api/interactions', { 
        customer_id: customerId, 
        interaction_type: type, 
        message: message 
    });

export const getHealthSummary = () => 
    api.get('/api/ai/health-summary');

export const getSentimentSummary = () => 
    api.get('/api/ai/sentiment-summary');

export const getAIInsights = () => 
    api.get('/api/ai/insights');

export const getAtRiskNotifications = () => 
    api.get('/api/notifications/at-risk');

export const getCustomerSegments = () => 
    api.get('/api/reports/customer-segments');

export const exportReport = () => 
    api.post('/api/reports/export');

export default api;