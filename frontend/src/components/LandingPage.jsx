import React from 'react';
import { Link } from 'react-router-dom';
import { Home, MessageCircle, BarChart3 } from 'lucide-react';

const LandingPage = () => {
  return (
    <div className="landing-page" data-testid="landing-page">
      <div className="landing-hero">
        <div className="hero-content">
          <div className="chat-logo" style={{ justifyContent: 'center', marginBottom: '2rem' }}>
            <div className="chat-logo-icon">
              <Home size={24} />
            </div>
            <span className="chat-logo-text">Dave's Real Estate</span>
          </div>
          
          <h1 className="hero-title" data-testid="hero-title">
            Find Your Perfect Home with Dave's Team
          </h1>
          
          <p className="hero-subtitle" data-testid="hero-subtitle">
            Whether you're buying or selling, our AI assistant is here to help you get started. 
            Chat with us to connect with Dave and take the first step towards your real estate goals.
          </p>
          
          <div className="hero-buttons">
            <Link to="/chat" className="btn-primary" data-testid="start-chat-btn">
              <MessageCircle size={20} />
              Start Chatting
            </Link>
            <Link to="/admin" className="btn-secondary" data-testid="admin-dashboard-btn">
              <BarChart3 size={20} />
              Admin Dashboard
            </Link>
          </div>
        </div>
        
        <div style={{ 
          marginTop: '4rem', 
          display: 'flex', 
          gap: '3rem', 
          flexWrap: 'wrap', 
          justifyContent: 'center' 
        }}>
          <FeatureCard 
            icon="🏠" 
            title="For Buyers" 
            description="Tell us what you're looking for and we'll connect you with Dave."
          />
          <FeatureCard 
            icon="💰" 
            title="For Sellers" 
            description="Ready to sell? Let us know about your property and timeline."
          />
          <FeatureCard 
            icon="💬" 
            title="Quick & Easy" 
            description="Natural conversation - no forms, just chat like you would with a friend."
          />
        </div>
      </div>
    </div>
  );
};

const FeatureCard = ({ icon, title, description }) => (
  <div style={{
    background: 'white',
    padding: '2rem',
    borderRadius: '20px',
    maxWidth: '280px',
    boxShadow: '0 4px 20px rgba(0,0,0,0.05)',
    textAlign: 'left'
  }} data-testid={`feature-card-${title.toLowerCase().replace(' ', '-')}`}>
    <div style={{ fontSize: '2.5rem', marginBottom: '1rem' }}>{icon}</div>
    <h3 style={{ 
      fontFamily: 'Manrope, sans-serif', 
      fontSize: '1.25rem', 
      marginBottom: '0.5rem',
      color: '#2D3436'
    }}>
      {title}
    </h3>
    <p style={{ color: '#636E72', fontSize: '0.95rem' }}>
      {description}
    </p>
  </div>
);

export default LandingPage;
