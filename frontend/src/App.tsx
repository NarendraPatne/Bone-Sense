import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import LandingPage from './components/LandingPage';
import PredictionApp from './components/PredictionApp';
import LoginPage from './components/LoginPage';
import SignupPage from './components/SignupPage';

type ViewState = 'landing' | 'login' | 'signup' | 'prediction';

function App() {
  const [view, setView] = useState<ViewState>('landing');
  const [user, setUser] = useState<any>(null);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    const storedToken = localStorage.getItem('token');
    const storedUser = localStorage.getItem('user');
    if (storedToken && storedUser) {
      setToken(storedToken);
      setUser(JSON.parse(storedUser));
    }
  }, []);

  const handleLoginSuccess = (newToken: string, newUser: any) => {
    setToken(newToken);
    setUser(newUser);
    localStorage.setItem('token', newToken);
    localStorage.setItem('user', JSON.stringify(newUser));
    setView('prediction');
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setView('landing');
  };

  const renderView = () => {
    switch (view) {
      case 'login':
        return (
          <LoginPage 
            onLoginSuccess={handleLoginSuccess}
            onNavigateToSignup={() => setView('signup')}
          />
        );
      case 'signup':
        return (
          <SignupPage 
            onSignupSuccess={handleLoginSuccess}
            onNavigateToLogin={() => setView('login')}
          />
        );
      case 'prediction':
        return (
          <PredictionApp 
            onBackToHome={() => setView('landing')} 
            user={user}
            onLogout={handleLogout}
          />
        );
      case 'landing':
      default:
        return (
          <LandingPage 
            onStartPrediction={() => {
              if (token) {
                setView('prediction');
              } else {
                setView('login');
              }
            }}
            onLoginClick={() => setView('login')}
            onSignupClick={() => setView('signup')}
            user={user}
            onLogout={handleLogout}
          />
        );
    }
  };

  return (
    <div className="min-h-screen bg-classic-ivory font-classic">
      <AnimatePresence mode="wait">
        <motion.div
          key={view}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.3 }}
        >
          {renderView()}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}

export default App;