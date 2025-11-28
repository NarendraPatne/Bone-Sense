import React from 'react';
import { motion } from 'framer-motion';
import { Microscope, LogOut, User as UserIcon } from 'lucide-react';

interface HeaderProps {
  user?: { name: string; email: string } | null;
  onLogin?: () => void;
  onSignup?: () => void;
  onLogout?: () => void;
  onLogoClick?: () => void;
}

const Header: React.FC<HeaderProps> = ({ user, onLogin, onSignup, onLogout, onLogoClick }) => {
  return (
    <motion.header
      initial={{ y: -100, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.8, ease: 'easeOut' }}
      className="bg-white shadow-lg border-b-4 border-medical-green relative z-50"
    >
      <div className="container mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          {/* Left spacer for balance */}
          <div className="flex-1"></div>

          {/* Centered Logo */}
          <motion.div
            whileHover={{ scale: 1.05 }}
            onClick={onLogoClick}
            className="flex items-center space-x-3 cursor-pointer absolute left-1/2 transform -translate-x-1/2"
          >
            <div className="relative">
              <Microscope className="w-10 h-10 text-classic-orange-500" />
            </div>
            <div className="text-center">
              <h1 className="text-2xl font-bold text-classic-text leading-none">
                Bone Sense
              </h1>
              <p className="text-classic-text-light text-xs font-medium">
                AI-Powered Detection
              </p>
            </div>
          </motion.div>

          {/* Right side - Auth buttons */}
          <div className="flex items-center space-x-4 flex-1 justify-end">
            {user ? (
              <div className="flex items-center space-x-4">
                <div className="flex items-center space-x-2 text-classic-text">
                  <div className="w-8 h-8 bg-classic-orange-100 rounded-full flex items-center justify-center">
                    <UserIcon className="w-4 h-4 text-classic-orange-600" />
                  </div>
                  <span className="font-medium hidden sm:block">{user.name}</span>
                </div>
                {onLogout && (
                  <button
                    onClick={onLogout}
                    className="flex items-center space-x-1 text-gray-500 hover:text-red-500 transition-colors"
                  >
                    <LogOut className="w-5 h-5" />
                    <span className="hidden sm:inline">Logout</span>
                  </button>
                )}
              </div>
            ) : (
              <div className="flex items-center space-x-3">
                {onLogin && (
                  <button
                    onClick={onLogin}
                    className="text-classic-text font-medium hover:text-classic-orange-500 transition-colors"
                  >
                    Login
                  </button>
                )}
                {onSignup && (
                  <button
                    onClick={onSignup}
                    className="bg-classic-orange-500 hover:bg-classic-orange-600 text-white px-4 py-2 rounded-lg font-medium transition-colors shadow-md hover:shadow-lg"
                  >
                    Sign Up
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </motion.header>
  );
};

export default Header;