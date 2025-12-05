import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { Home, Send, ArrowLeft } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const ChatInterface = () => {
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [isComplete, setIsComplete] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    startNewChat();
  }, []);

  const startNewChat = async () => {
    try {
      setIsLoading(true);
      const newSessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
      const response = await axios.post(`${API}/chat/start?session_id=${newSessionId}`);
      
      setSessionId(response.data.session_id);
      if (response.data.message) {
        setMessages([{
          role: 'assistant',
          content: response.data.message
        }]);
      }
    } catch (error) {
      console.error('Error starting chat:', error);
      toast.error('Failed to start chat. Please refresh the page.');
      // Fallback greeting
      setMessages([{
        role: 'assistant',
        content: "Hey there! 👋 Are you looking to buy or sell a home today?"
      }]);
      setSessionId(`session_${Date.now()}`);
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  };

  const sendMessage = async () => {
    if (!inputValue.trim() || isLoading || isComplete) return;

    const userMessage = inputValue.trim();
    setInputValue('');
    
    // Add user message immediately
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);

    try {
      const response = await axios.post(`${API}/chat`, {
        session_id: sessionId,
        message: userMessage
      });

      // Add assistant response
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: response.data.response 
      }]);

      if (response.data.is_complete) {
        setIsComplete(true);
        toast.success('Thanks for chatting! Dave will be in touch soon.');
      }
    } catch (error) {
      console.error('Error sending message:', error);
      toast.error('Failed to send message. Please try again.');
      // Add error message
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: "I apologize, I'm having a moment here. Could you please repeat that?" 
      }]);
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="chat-page" data-testid="chat-page">
      <header className="chat-header">
        <Link to="/" className="chat-logo" data-testid="chat-logo">
          <div className="chat-logo-icon">
            <Home size={20} />
          </div>
          <span className="chat-logo-text">Dave's Real Estate</span>
        </Link>
        <Link to="/" style={{ 
          display: 'flex', 
          alignItems: 'center', 
          gap: '0.5rem',
          color: '#636E72',
          textDecoration: 'none',
          fontSize: '0.9rem'
        }} data-testid="back-home-btn">
          <ArrowLeft size={18} />
          Back to Home
        </Link>
      </header>

      <div className="chat-container">
        <div className="chat-messages" data-testid="chat-messages">
          {messages.map((message, index) => (
            <div 
              key={index} 
              className={`message ${message.role}`}
              data-testid={`message-${message.role}-${index}`}
            >
              <div className="message-avatar">
                {message.role === 'assistant' ? '🏠' : '👤'}
              </div>
              <div className="message-bubble">
                {message.content}
              </div>
            </div>
          ))}
          
          {isLoading && (
            <div className="message assistant" data-testid="typing-indicator">
              <div className="message-avatar">🏠</div>
              <div className="message-bubble">
                <div className="typing-indicator">
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                </div>
              </div>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>

        <div className="chat-input-container">
          <div className="chat-input-wrapper">
            <input
              ref={inputRef}
              type="text"
              className="chat-input"
              placeholder={isComplete ? "Chat completed! Dave will be in touch." : "Type your message..."}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={isLoading || isComplete}
              data-testid="chat-input"
            />
            <button
              className="chat-send-btn"
              onClick={sendMessage}
              disabled={isLoading || !inputValue.trim() || isComplete}
              data-testid="send-btn"
            >
              <Send size={20} />
            </button>
          </div>
          
          {isComplete && (
            <div style={{ 
              textAlign: 'center', 
              marginTop: '1rem',
              color: '#636E72',
              fontSize: '0.9rem'
            }}>
              <button
                onClick={() => {
                  setMessages([]);
                  setIsComplete(false);
                  startNewChat();
                }}
                style={{
                  background: 'transparent',
                  border: '1px solid #C67B5C',
                  color: '#C67B5C',
                  padding: '0.5rem 1rem',
                  borderRadius: '20px',
                  cursor: 'pointer',
                  fontSize: '0.9rem'
                }}
                data-testid="new-chat-btn"
              >
                Start a New Conversation
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;
