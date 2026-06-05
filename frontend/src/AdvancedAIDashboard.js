import React, { useState, useEffect } from 'react';
import { Line, Pie, Bar } from 'react-chartjs-2';
import {
    Chart as ChartJS,
    CategoryScale,
    LinearScale,
    PointElement,
    LineElement,
    BarElement,
    ArcElement,
    Title,
    Tooltip,
    Legend,
    Filler
} from 'chart.js';
import { getHealthSummary, getSentimentSummary, getAIInsights, addInteraction, getAtRiskNotifications, getCustomerSegments, exportReport } from './api';
import axios from 'axios';

ChartJS.register(
    CategoryScale,
    LinearScale,
    PointElement,
    LineElement,
    BarElement,
    ArcElement,
    Title,
    Tooltip,
    Legend,
    Filler
);

const API_URL = 'http://127.0.0.1:8000';

function AdvancedAIDashboard() {
    const [healthData, setHealthData] = useState([]);
    const [sentimentSummary, setSentimentSummary] = useState({});
    const [insights, setInsights] = useState([]);
    const [segments, setSegments] = useState(null);
    const [notifications, setNotifications] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedCustomer, setSelectedCustomer] = useState(null);
    const [feedbackText, setFeedbackText] = useState('');
    const [feedbackResult, setFeedbackResult] = useState(null);
    const [exporting, setExporting] = useState(false);

    useEffect(() => {
        loadAllData();
        const interval = setInterval(loadAllData, 30000);
        return () => clearInterval(interval);
    }, []);

    const loadAllData = async () => {
        try {
            setLoading(true);
            const [healthRes, sentimentRes, insightsRes, notificationsRes, segmentsRes] = await Promise.all([
                getHealthSummary(),
                getSentimentSummary(),
                getAIInsights(),
                getAtRiskNotifications(),
                getCustomerSegments()
            ]);
            setHealthData(healthRes.data);
            setSentimentSummary(sentimentRes.data);
            setInsights(insightsRes.data);
            setNotifications(notificationsRes.data);
            setSegments(segmentsRes.data);
        } catch (error) {
            console.error('Error loading AI data:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleExportReport = async () => {
        setExporting(true);
        try {
            const response = await exportReport();
            alert(`✅ Report exported: ${response.data.filename}`);
        } catch (error) {
            console.error('Error exporting:', error);
            alert('Failed to export report');
        } finally {
            setExporting(false);
        }
    };

    const handleAddFeedback = async (customerId, customerName) => {
        if (!feedbackText.trim()) {
            alert('Please enter feedback message');
            return;
        }

        try {
            const response = await addInteraction(customerId, 'feedback', feedbackText);
            setFeedbackResult({ sentiment: response.data.sentiment, score: response.data.score });
            alert(`🤖 AI Analysis: ${response.data.sentiment.toUpperCase()} (Score: ${response.data.score})`);
            loadAllData();
            setFeedbackText('');
            setSelectedCustomer(null);
            setTimeout(() => setFeedbackResult(null), 3000);
        } catch (error) {
            console.error('Error adding feedback:', error);
            alert('Failed to add feedback');
        }
    };

    // Prepare chart data
    const hasSentimentData = Object.keys(sentimentSummary).length > 0;
    
    const sentimentChartData = {
        labels: hasSentimentData ? Object.keys(sentimentSummary).map(s => s.toUpperCase()) : ['No Data'],
        datasets: [{
            data: hasSentimentData ? Object.values(sentimentSummary).map(s => s.count) : [1],
            backgroundColor: hasSentimentData ? ['#28a745', '#ffc107', '#dc3545'] : ['#6c757d'],
            borderWidth: 0
        }]
    };

    const healthyCount = healthData.filter(c => c.health_score >= 70).length;
    const atRiskCount = healthData.filter(c => c.health_score >= 40 && c.health_score < 70).length;
    const criticalCount = healthData.filter(c => c.health_score < 40).length;

    const healthChartData = {
        labels: ['Healthy (70-100)', 'At Risk (40-69)', 'Critical (0-39)'],
        datasets: [{
            label: 'Number of Customers',
            data: [healthyCount, atRiskCount, criticalCount],
            backgroundColor: ['#28a745', '#ffc107', '#dc3545'],
            borderRadius: 10
        }]
    };

    const getHealthColor = (score) => {
        if (score >= 70) return '#28a745';
        if (score >= 40) return '#ffc107';
        return '#dc3545';
    };

    if (loading) {
        return <div className="ai-dashboard"><h2>🤖 Loading AI Dashboard...</h2></div>;
    }

    return (
        <div className="ai-dashboard">
            <div className="dashboard-header">
                <h2>🤖 AI-Powered Intelligence Dashboard</h2>
                <button className="btn-export" onClick={handleExportReport} disabled={exporting}>
                    {exporting ? '📄 Exporting...' : '📄 Export Report'}
                </button>
            </div>

            {/* Charts Row */}
            <div className="charts-row">
                <div className="chart-card">
                    <h3>📊 Sentiment Distribution</h3>
                    {!hasSentimentData ? (
                        <p style={{ textAlign: 'center', padding: '20px' }}>No feedback yet. Add customer feedback to see sentiment analysis!</p>
                    ) : (
                        <>
                            <div className="pie-chart-container">
                                <Pie data={sentimentChartData} options={{ responsive: true, maintainAspectRatio: true }} />
                            </div>
                            <div className="chart-stats">
                                {Object.entries(sentimentSummary).map(([sentiment, data]) => (
                                    <div key={sentiment} className={`stat-badge ${sentiment}`}>
                                        {sentiment}: {data.count} (Score: {data.avg_score})
                                    </div>
                                ))}
                            </div>
                        </>
                    )}
                </div>

                <div className="chart-card">
                    <h3>💚 Customer Health Distribution</h3>
                    {healthData.length === 0 ? (
                        <p style={{ textAlign: 'center', padding: '20px' }}>No customers found. Add customers to see health distribution!</p>
                    ) : (
                        <Bar data={healthChartData} options={{ 
                            responsive: true, 
                            maintainAspectRatio: true,
                            scales: { y: { beginAtZero: true, title: { display: true, text: 'Number of Customers' } } }
                        }} />
                    )}
                </div>

                {segments && (
                    <div className="chart-card">
                        <h3>💰 Revenue by Segment</h3>
                        <div className="revenue-stats">
                            <div className="revenue-item healthy">
                                <span>Healthy Customers</span>
                                <strong>${segments.healthy_revenue?.toLocaleString() || 0}</strong>
                                <small>{segments.healthy_count || 0} customers</small>
                            </div>
                            <div className="revenue-item at-risk">
                                <span>At Risk Customers</span>
                                <strong>${segments.at_risk_revenue?.toLocaleString() || 0}</strong>
                                <small>{segments.at_risk_count || 0} customers</small>
                            </div>
                            <div className="revenue-item critical">
                                <span>Critical Customers</span>
                                <strong>${segments.critical_revenue?.toLocaleString() || 0}</strong>
                                <small>{segments.critical_count || 0} customers</small>
                            </div>
                        </div>
                    </div>
                )}
            </div>

            {/* AI Insights */}
            <div className="insights-container">
                <h3>💡 AI-Generated Insights</h3>
                <div className="insights-grid">
                    {insights.length === 0 ? (
                        <p>No insights yet. Add customer feedback to generate AI insights!</p>
                    ) : (
                        insights.map((insight, index) => (
                            <div key={index} className={`insight-card ${insight.type}`}>
                                <div className="insight-icon">
                                    {insight.type === 'warning' && '⚠️'}
                                    {insight.type === 'alert' && '🔴'}
                                    {insight.type === 'success' && '✅'}
                                    {insight.type === 'info' && '💡'}
                                </div>
                                <div className="insight-content">
                                    <h4>{insight.title}</h4>
                                    <p>{insight.message}</p>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* Customer Alerts */}
            <div id="alerts-section" className="alerts-section">
                <h3>🚨 Customer Alerts & Recommendations</h3>
                <div className="alerts-grid">
                    {notifications.length === 0 ? (
                        <p className="no-alerts">✅ No active alerts! All customers are healthy.</p>
                    ) : (
                        notifications.map((alert, index) => (
                            <div key={index} className={`alert-card ${alert.status.toLowerCase().replace(' ', '-')}`}>
                                <div className="alert-header">
                                    <strong>{alert.customer_name}</strong>
                                    <span className="alert-score">{alert.health_score}%</span>
                                </div>
                                <p className="alert-message">{alert.customer_name} is {alert.status.toLowerCase()} with {alert.health_score}% health score</p>
                                <p className="alert-action">🎯 {alert.suggested_action}</p>
                                <button 
                                    className="btn-feedback-small"
                                    onClick={() => setSelectedCustomer({ customer_id: alert.customer_id, customer_name: alert.customer_name })}
                                >
                                    📝 Add Feedback
                                </button>
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* Detailed Customer Health Scores */}
            <div className="health-section">
                <h3>💚 Detailed Customer Health Scores</h3>
                <div className="health-grid">
                    {healthData.length === 0 ? (
                        <p>No customers found. Add customers to see health scores!</p>
                    ) : (
                        healthData.map((customer) => (
                            <div key={customer.customer_id} className="health-card">
                                <div className="health-header">
                                    <strong>{customer.customer_name}</strong>
                                    <span className={`health-status ${customer.status.toLowerCase().replace(' ', '-')}`}>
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
                                    <span>💰 ${customer.total_purchases?.toLocaleString() || 0}</span>
                                    <span>📦 {customer.total_orders || 0} orders</span>
                                </div>
                                <button 
                                    className="btn-feedback"
                                    onClick={() => setSelectedCustomer({ customer_id: customer.customer_id, customer_name: customer.customer_name })}
                                >
                                    📝 Add Feedback
                                </button>
                            </div>
                        ))
                    )}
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
                            <button onClick={() => handleAddFeedback(selectedCustomer.customer_id, selectedCustomer.customer_name)}>
                                🔍 Analyze & Save
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default AdvancedAIDashboard;