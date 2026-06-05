import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API_URL = 'http://127.0.0.1:8000';

function AIPredictions() {
    const [predictions, setPredictions] = useState([]);
    const [highRisk, setHighRisk] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedCustomer, setSelectedCustomer] = useState(null);
    const [customerDetails, setCustomerDetails] = useState(null);

    useEffect(() => {
        loadPredictions();
        loadHighRisk();
    }, []);

    const getAuthHeaders = () => {
        const token = localStorage.getItem('access_token');
        return {
            headers: { Authorization: `Bearer ${token}` }
        };
    };

    const loadPredictions = async () => {
        try {
            const response = await axios.get(`${API_URL}/api/ai/all-predictions`, getAuthHeaders());
            setPredictions(response.data);
        } catch (error) {
            console.error('Error loading predictions:', error);
        } finally {
            setLoading(false);
        }
    };

    const loadHighRisk = async () => {
        try {
            const response = await axios.get(`${API_URL}/api/ai/high-risk-customers`, getAuthHeaders());
            setHighRisk(response.data);
        } catch (error) {
            console.error('Error loading high risk:', error);
        }
    };

    const loadCustomerPredictions = async (customerId) => {
        try {
            const response = await axios.get(`${API_URL}/api/ai/predictions/${customerId}`, getAuthHeaders());
            setCustomerDetails(response.data);
        } catch (error) {
            console.error('Error loading customer details:', error);
        }
    };

    const getRiskColor = (probability) => {
        if (probability >= 70) return '#dc3545';
        if (probability >= 40) return '#ffc107';
        return '#28a745';
    };

    const getRiskText = (probability) => {
        if (probability >= 70) return 'High Risk';
        if (probability >= 40) return 'Medium Risk';
        return 'Low Risk';
    };

    if (loading) {
        return <div className="ai-predictions"><h2>🤖 Loading AI Predictions...</h2></div>;
    }

    return (
        <div className="ai-predictions">
            <h2>🤖 Advanced AI Predictions</h2>
            
            {/* High Risk Alerts */}
            {highRisk.length > 0 && (
                <div className="high-risk-alerts">
                    <h3>🚨 High Churn Risk Customers ({highRisk.length})</h3>
                    <div className="risk-cards">
                        {highRisk.map((customer) => (
                            <div key={customer.customer_id} className="risk-card">
                                <strong>{customer.customer_name}</strong>
                                <span style={{ color: '#dc3545', fontWeight: 'bold' }}>
                                    {customer.churn_probability}% churn risk
                                </span>
                                <button onClick={() => {
                                    setSelectedCustomer(customer.customer_id);
                                    loadCustomerPredictions(customer.customer_id);
                                }}>🔮 View AI Insights</button>
                            </div>
                        ))}
                    </div>
                </div>
            )}
            
            {/* All Customers Predictions Table */}
            <div className="predictions-table">
                <h3>📊 Customer AI Predictions</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Customer</th>
                            <th>Health Score</th>
                            <th>Churn Risk</th>
                            <th>Next Purchase</th>
                            <th>Lifetime Value</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {predictions.map((customer) => (
                            <tr key={customer.customer_id}>
                                <td>{customer.customer_name}</td>
                                <td>{customer.health_score}%</td>
                                <td style={{ color: getRiskColor(customer.churn_probability), fontWeight: 'bold' }}>
                                    {getRiskText(customer.churn_probability)} ({customer.churn_probability}%)
                                </td>
                                <td>{customer.next_purchase_date || 'Insufficient data'}</td>
                                <td>${customer.lifetime_value?.toLocaleString() || 0}</td>
                                <td>
                                    <button onClick={() => {
                                        setSelectedCustomer(customer.customer_id);
                                        loadCustomerPredictions(customer.customer_id);
                                    }}>🔮 Predictions</button>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            {/* Customer Details Modal */}
            {selectedCustomer && customerDetails && (
                <div className="modal-overlay" onClick={() => setSelectedCustomer(null)}>
                    <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                        <h3>🔮 AI Predictions Details</h3>
                        <div className="predictions-details">
                            <div className="prediction-card">
                                <span className="prediction-label">⚠️ Churn Probability</span>
                                <span className="prediction-value">{customerDetails.churn_probability}%</span>
                            </div>
                            <div className="prediction-card">
                                <span className="prediction-label">📅 Next Purchase Date</span>
                                <span className="prediction-value">{customerDetails.next_purchase_date || 'Insufficient data'}</span>
                            </div>
                            <div className="prediction-card">
                                <span className="prediction-label">💰 Predicted Lifetime Value</span>
                                <span className="prediction-value">${customerDetails.lifetime_value?.toLocaleString() || 0}</span>
                            </div>
                            <div className="prediction-card">
                                <span className="prediction-label">🎁 Product Recommendations</span>
                                <div className="recommendations">
                                    {customerDetails.recommendations?.length > 0 ? (
                                        customerDetails.recommendations.map((rec, idx) => (
                                            <div key={idx} className="rec-item">
                                                {rec.name} - ${rec.price}
                                            </div>
                                        ))
                                    ) : (
                                        <span>No recommendations available</span>
                                    )}
                                </div>
                            </div>
                        </div>
                        <button onClick={() => setSelectedCustomer(null)}>Close</button>
                    </div>
                </div>
            )}
        </div>
    );
}

export default AIPredictions;