import React, { useState } from 'react';
import { login } from './api';

function Login({ onLogin, onSwitchToCustomerPortal }) {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError('');

        try {
            const response = await login(username, password);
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
                    <h1>👨‍💼 Employee Portal</h1>
                    <p>Login for Admin, Managers, and Agents</p>
                </div>
                
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>Username</label>
                        <input
                            type="text"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            placeholder="Enter username"
                            required
                        />
                    </div>
                    
                    <div className="form-group">
                        <label>Password</label>
                        <input
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            placeholder="Enter password"
                            required
                        />
                    </div>
                    
                    {error && <div className="error-message">{error}</div>}
                    
                    <button type="submit" disabled={loading}>
                        {loading ? 'Logging in...' : 'Login'}
                    </button>
                </form>
                
                <div className="login-footer">
                    <p>Need customer access? <button onClick={onSwitchToCustomerPortal} className="link-btn">Go to Customer Portal →</button></p>
                </div>
                
                <div className="demo-accounts">
                    <p>Demo Accounts:</p>
                    
                    <ul>
                        <li><strong>admin</strong> / admin123</li>
                        <li><strong>manager</strong> / manager123</li>
                        <li><strong>agent</strong> / agent123</li>
                    </ul>
                </div>
            </div>
        </div>
    );
}

export default Login;