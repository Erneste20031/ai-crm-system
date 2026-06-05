import React, { useState } from 'react';
import axios from 'axios';

const API_URL = 'http://127.0.0.1:8000';

function CustomerLogin({ onLogin, onSwitchToRegister, onSwitchToEmployeePortal }) {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError('');

        try {
            const response = await axios.post(`${API_URL}/api/auth/login`, {
                username: username,
                password: password
            });
            
            const { access_token, user } = response.data;
            
            localStorage.setItem('access_token', access_token);
            localStorage.setItem('user', JSON.stringify(user));
            
            onLogin(user);
        } catch (err) {
            setError(err.response?.data?.detail || 'Invalid credentials');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="login-container">
            <div className="login-card">
                <div className="login-header">
                    <h1>👤 Customer Portal</h1>
                    <p>Login to submit feedback and track your requests</p>
                </div>
                
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>Username or Email</label>
                        <input
                            type="text"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            placeholder="Enter your username or email"
                            required
                        />
                    </div>
                    
                    <div className="form-group">
                        <label>Password</label>
                        <input
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            placeholder="Enter your password"
                            required
                        />
                    </div>
                    
                    {error && <div className="error-message">{error}</div>}
                    
                    <button type="submit" disabled={loading}>
                        {loading ? 'Logging in...' : 'Login'}
                    </button>
                </form>
                
                <div className="login-footer">
                    <p>Don't have an account? <button onClick={onSwitchToRegister} className="link-btn">Register here</button></p>
                    <p>Need employee access? <button onClick={onSwitchToEmployeePortal} className="link-btn">Go to Employee Portal →</button></p>
                </div>
            </div>
        </div>
    );
}

export default CustomerLogin;