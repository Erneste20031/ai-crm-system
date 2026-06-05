import React, { useState, useEffect } from 'react';
import { getHealthSummary, getSentimentSummary, getAIInsights, addInteraction } from './api';

function AIDashboard() {
    const [healthData, setHealthData] = useState([]);
    const [sentimentSummary, setSentimentSummary] = useState({});
    const [insights, setInsights] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedCustomer, setSelectedCustomer] = useState(null);
    const [feedbackText, setFeedbackText] = useState('');
    const [feedbackResult, setFeedbackResult] = useState(null);

    useEffect(() => {
        loadAIData();
    }, []);

    const loadAIData = async () => {
        try {
            setLoading(true);
            const [healthRes, sentimentRes, insightsRes] = await Promise.all([
                getHealthSummary(),
                getSentimentSummary(),
                getAIInsights()
            ]);
            setHealthData(healthRes.data);
            setSentimentSummary(sentimentRes.data);
            setInsights(insightsRes.data);
        } catch (error) {
            console.error('Error loading AI data:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleAddFeedback = async (customerId) => {
        if (!feedbackText.trim()) {
            alert('Please enter feedback message');
            return;
        }

        try {
            const response = await addInteraction(customerId, 'feedback', feedbackText);
            setFeedbackResult(response.data);
            alert(`🤖 AI Analysis: ${response.data.sentiment.toUpperCase()} (Score: ${response.data.score})`);
            
            // Refresh data
            loadAIData();
            setFeedbackText('');
            setSelectedCustomer(null);
            
            // Clear result after 3 seconds
            setTimeout(() => setFeedbackResult(null), 3000);
        } catch (error) {
            console.error('Error adding feedback:', error);
            alert('Failed to add feedback');
        }
    };

    const getHealthColor = (score) => {
        if (score >= 70) return '#28a745';
        if (score >= 40) return '#ffc107';
        return '#dc3545';
    };

    const getHealthStatusClass = (status) => {
        return status.toLowerCase().replace(' ', '-');
    };

    const getInsightIcon = (type) => {
        switch(type) {
            case 'warning': return '⚠️';
            case 'alert': return '🔴';
            case 'success': return '✅';
            default: return '💡';
        }
    };

    if (loading) {
        return <div className="ai-dashboard"><h2>🤖 Loading AI Insights...</h2></div>;
    }

    return (
        <div className="ai-dashboard">
            <h2>🤖 AI-Powered Insights Dashboard</h2>
            
            {/* Insights Cards */}
            <div className="insights-container">
                {insights.map((insight, index) => (
                    <div key={index} className={`insight-card ${insight.type}`}>
                        <div className="insight-icon">{getInsightIcon(insight.type)}</div>
                        <div className="insight-content">
                            <h4>{insight.title}</h4>
                            <p>{insight.message}</p>
                        </div>
                    </div>
                ))}
            </div>

            {/* Sentiment Summary */}
            <div className="sentiment-section">
                <h3>📊 Sentiment Analysis Summary</h3>
                <div className="sentiment-stats">
                    {Object.keys(sentimentSummary).length === 0 ? (
                        <p>No feedback analyzed yet. Add customer feedback to see sentiment analysis!</p>
                    ) : (
                        Object.entries(sentimentSummary).map(([sentiment, data]) => (
                            <div key={sentiment} className={`sentiment-card ${sentiment}`}>
                                <span className="sentiment-label">{sentiment.toUpperCase()}</span>
                                <span className="sentiment-count">{data.count} interactions</span>
                                <span className="sentiment-score">Score: {data.avg_score}</span>
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* Customer Health Scores */}
            <div className="health-section">
                <h3>💚 Customer Health Scores</h3>
                <div className="health-grid">
                    {healthData.map((customer) => (
                        <div key={customer.customer_id} className="health-card">
                            <div className="health-header">
                                <strong>{customer.customer_name}</strong>
                                <span className={`health-status ${getHealthStatusClass(customer.status)}`}>
                                    {customer.status}
                                </span>
                            </div>
                            <div className="health-score">
                                <div className="score-bar">
                                    <div 
                                        className="score-fill" 
                                        style={{ 
                                            width: `${customer.health_score}%`,
                                            backgroundColor: getHealthColor(customer.health_score)
                                        }}
                                    />
                                </div>
                                <span className="score-value">{customer.health_score}%</span>
                            </div>
                            <div className="health-stats">
                                <span>💰 ${customer.total_purchases.toLocaleString()}</span>
                                <span>📦 {customer.total_orders} orders</span>
                            </div>
                            <button 
                                className="btn-feedback"
                                onClick={() => setSelectedCustomer(customer)}
                            >
                                📝 Add Feedback
                            </button>
                        </div>
                    ))}
                </div>
            </div>

            {/* Feedback Modal */}
            {selectedCustomer && (
                <div className="modal-overlay" onClick={() => {
                    setSelectedCustomer(null);
                    setFeedbackResult(null);
                }}>
                    <div className="modal-content" onClick={(e) => e.stopPropagation()}>
                        <h3>Add Feedback for {selectedCustomer.customer_name}</h3>
                        <textarea
                            rows="4"
                            value={feedbackText}
                            onChange={(e) => setFeedbackText(e.target.value)}
                            placeholder="Enter customer feedback or review..."
                            style={{ width: '100%', padding: '10px', margin: '10px 0', borderRadius: '8px', border: '2px solid #ddd' }}
                        />
                        {feedbackResult && (
                            <div className={`sentiment-result ${feedbackResult.sentiment}`}>
                                🤖 AI Analysis: {feedbackResult.sentiment.toUpperCase()} 
                                (Score: {feedbackResult.score})
                            </div>
                        )}
                        <div className="form-buttons">
                            <button onClick={() => {
                                setSelectedCustomer(null);
                                setFeedbackResult(null);
                                setFeedbackText('');
                            }}>Cancel</button>
                            <button onClick={() => handleAddFeedback(selectedCustomer.customer_id)}>
                                🔍 Analyze & Save
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default AIDashboard;