import React from 'react';
import { motion } from 'framer-motion';
import { Heart } from 'lucide-react';

const Footer: React.FC = () => {
  return (
    <motion.footer
      className="bg-white border-t border-classic-orange-200 mt-16"
    >
      <div className="container mx-auto px-4 py-8">
        <div className="text-center">
          <p className="text-classic-text-light flex items-center justify-center space-x-2">
            <span>Made with</span>
            <Heart className="w-4 h-4 text-classic-orange-500" />
            <span>for fighting with Bone Cancer</span>
          </p>
        </div>
      </div>
    </motion.footer>
  );
};

export default Footer;