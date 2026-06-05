import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API_URL = 'http://127.0.0.1:8000';

function CustomerDashboard({ onLogout }) {
    const [healthData, setHealthData] = useState(null);
    const [feedback, setFeedback] = useState('');
    const [rating, setRating] = useState(0);
    const [submitting, setSubmitting] = useState(false);
    const [aiResponse, setAiResponse] = useState(null);
    const [feedbackHistory, setFeedbackHistory] = useState([]);
    const [loading, setLoading] = useState(true);
    const [currentUser, setCurrentUser] = useState(null);

    useEffect(() => {
        // Get current user from localStorage
        const user = localStorage.getItem('user');
        if (user) {
            setCurrentUser(JSON.parse(user));
        }
        loadData();
        loadFeedbackHistory();
    }, []);

    const getAuthHeaders = () => {
        const token = localStorage.getItem('access_token');
        return {
            headers: { Authorization: `Bearer ${token}` }
        };
    };

    const loadData = async () => {
        try {
            const response = await axios.get(`${API_URL}/api/customer/my-health`, getAuthHeaders());
            setHealthData(response.data);
        } catch (error) {
            console.error('Error loading health data:', error);
            if (error.response?.status === 401) {
                onLogout();
            }
        } finally {
            setLoading(false);
        }
    };

    const loadFeedbackHistory = async () => {
        try {
            const response = await axios.get(`${API_URL}/api/customer/my-feedback`, getAuthHeaders());
            setFeedbackHistory(response.data);
        } catch (error) {
            console.error('Error loading feedback:', error);
        }
    };

    const handleSubmitFeedback = async () => {
        if (!feedback.trim()) {
            alert('Please enter your feedback');
            return;
        }

        setSubmitting(true);
        try {
            const response = await axios.post(`${API_URL}/api/customer/feedback`, 
                { message: feedback, rating: rating },
                getAuthHeaders()
            );
            
            setAiResponse(response.data.ai_response);
            setFeedback('');
            setRating(0);
            loadData();
            loadFeedbackHistory();
            
            setTimeout(() => setAiResponse(null), 10000);
        } catch (error) {
            console.error('Error submitting feedback:', error);
            const errorMsg = error.response?.data?.detail || 'Failed to submit feedback. Please try again.';
            alert(errorMsg);
        } finally {
            setSubmitting(false);
        }
    };

    const getHealthColor = (score) => {
        if (score >= 70) return '#28a745';
        if (score >= 40) return '#ffc107';
        return '#dc3545';
    };

    const getSentimentEmoji = (sentiment) => {
        if (sentiment === 'positive') return '😊';
        if (sentiment === 'negative') return '😞';
        return '😐';
    };

    if (loading) {
        return <div className="customer-dashboard"><h2>Loading your dashboard...</h2></div>;
    }

    return (
        <div className="customer-dashboard">
            <div className="dashboard-header">
                <h2>🎯 Welcome, {healthData?.customer_name || currentUser?.full_name || 'Customer'}!</h2>
                <button onClick={onLogout} className="logout-btn">Logout</button>
            </div>
            
            <p>Share your feedback and get AI-powered responses instantly.</p>

            {/* Health Score Card */}
            {healthData && (
                <div className="health-card-large">
                    <h3>Your Customer Health Score</h3>
                    <div className="health-score-large">
                        <div className="score-bar-large">
                            <div 
                                className="score-fill-large"
                                style={{ 
                                    width: `${healthData.health_score}%`,
                                    backgroundColor: getHealthColor(healthData.health_score)
                                }}
                            />
                        </div>
                        <span className="score-value-large">{healthData.health_score}%</span>
                    </div>
                    <div className="health-stats-large">
                        <div>💰 Total Purchases: ${healthData.total_purchases?.toLocaleString() || 0}</div>
                        <div>📦 Total Orders: {healthData.total_orders || 0}</div>
                        <div>📝 Feedback Given: {healthData.feedback_count || 0}</div>
                    </div>
                </div>
            )}

            {/* Feedback Form */}
            <div className="feedback-form">
                <h3>📝 Share Your Feedback</h3>
                
                <div className="rating-stars">
                    <label>Your Rating (Optional):</label>
                    <div className="stars">
                        {[1, 2, 3, 4, 5].map((star) => (
                            <button
                                key={star}
                                className={`star-btn ${rating >= star ? 'active' : ''}`}
                                onClick={() => setRating(star)}
                            >
                                {star} ⭐
                            </button>
                        ))}
                    </div>
                </div>

                <textarea
                    rows="5"
                    value={feedback}
                    onChange={(e) => setFeedback(e.target.value)}
                    placeholder="Write your feedback here... Tell us about your experience with our products or service."
                    className="feedback-textarea"
                />

                <button 
                    onClick={handleSubmitFeedback} 
                    disabled={submitting}
                    className="submit-feedback-btn"
                >
                    {submitting ? '🤖 Analyzing...' : '📤 Submit Feedback & Get AI Response'}
                </button>
            </div>

            {/* AI Response */}
            {aiResponse && (
                <div className="ai-response-card">
                    <div className="ai-icon">🤖</div>
                    <div className="ai-content">
                        <h4>AI Response:</h4>
                        <p>{aiResponse.message}</p>
                        <p className="ai-action">{aiResponse.action}</p>
                    </div>
                </div>
            )}

            {/* Feedback History */}
            {feedbackHistory.length > 0 && (
                <div className="feedback-history">
                    <h3>📋 Your Recent Feedback</h3>
                    {feedbackHistory.map((item, index) => (
                        <div key={index} className="history-item">
                            <div className={`sentiment-badge ${item.sentiment}`}>
                                {getSentimentEmoji(item.sentiment)} {item.sentiment}
                            </div>
                            <p>{item.message}</p>
                            <small>{new Date(item.created_at).toLocaleDateString()}</small>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}

export default CustomerDashboard;