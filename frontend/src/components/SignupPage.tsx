import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { User, Mail, Lock, ArrowRight, AlertCircle } from 'lucide-react';
import axios from 'axios';

import Header from './Header';

interface SignupPageProps {
  onSignupSuccess: (token: string, user: any) => void;
  onNavigateToLogin: () => void;
}

const SignupPage: React.FC<SignupPageProps> = ({ onSignupSuccess, onNavigateToLogin }) => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const env = (import.meta as any).env;
  const API_BASE_URL = env?.VITE_API_BASE
    || (env?.MODE === 'production' ? 'https://your-vercel-domain.vercel.app/api' : 'http://127.0.0.1:5000');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      console.log('Attempting signup to:', `${API_BASE_URL}/signup`);
      const response = await axios.post(`${API_BASE_URL}/signup`, {
        name,
        email,
        password
      });

      if (response.data.success) {
        onSignupSuccess(response.data.token, response.data.user);
      } else {
        setError(response.data.message || 'Signup failed');
      }
    } catch (err: any) {
      console.error('Signup error details:', err);
      const msg = err.response?.data?.message || err.message || 'An error occurred during signup';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-classic-ivory font-classic">
      <Header />
      <div className="flex items-center justify-center px-4 py-12">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white p-8 rounded-2xl shadow-xl w-full max-w-md border border-classic-orange-100"
      >
        <div className="text-center mb-8">
          <h2 className="text-3xl font-bold text-classic-text mb-2">Create Account</h2>
          <p className="text-classic-text-light">Join Bone Sense for advanced diagnostics</p>
        </div>

        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg flex items-center space-x-2 text-red-700">
            <AlertCircle className="w-5 h-5" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-classic-text mb-2">Full Name</label>
            <div className="relative">
              <User className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full pl-10 pr-4 py-3 rounded-lg border border-gray-200 focus:border-classic-orange-500 focus:ring-2 focus:ring-classic-orange-200 outline-none transition-all"
                placeholder="Dr. John Doe"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-classic-text mb-2">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-10 pr-4 py-3 rounded-lg border border-gray-200 focus:border-classic-orange-500 focus:ring-2 focus:ring-classic-orange-200 outline-none transition-all"
                placeholder="doctor@hospital.com"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-classic-text mb-2">Password</label>
            <div className="relative">
              <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-10 pr-4 py-3 rounded-lg border border-gray-200 focus:border-classic-orange-500 focus:ring-2 focus:ring-classic-orange-200 outline-none transition-all"
                placeholder="••••••••"
                required
              />
            </div>
          </div>

          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            type="submit"
            disabled={loading}
            className={`w-full bg-classic-orange-500 hover:bg-classic-orange-600 text-white font-medium py-3 rounded-lg transition-colors flex items-center justify-center space-x-2 ${loading ? 'opacity-70 cursor-not-allowed' : ''}`}
          >
            <span>{loading ? 'Create Account' : 'Sign Up'}</span>
            {!loading && <ArrowRight className="w-5 h-5" />}
          </motion.button>
        </form>

        <div className="mt-8 text-center">
          <p className="text-classic-text-light">
            Already have an account?{' '}
            <button
              onClick={onNavigateToLogin}
              className="text-classic-orange-600 font-medium hover:underline"
            >
              Sign in
            </button>
          </p>
        </div>
      </motion.div>
      </div>
    </div>
  );
};

export default SignupPage;
