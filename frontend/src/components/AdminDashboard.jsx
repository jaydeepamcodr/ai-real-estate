import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Home, Users, TrendingUp, UserPlus, Eye, Trash2, RefreshCw, ArrowLeft } from 'lucide-react';
import axios from 'axios';
import { toast } from 'sonner';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AdminDashboard = () => {
  const [leads, setLeads] = useState([]);
  const [stats, setStats] = useState({ total: 0, buyers: 0, sellers: 0, new: 0 });
  const [filter, setFilter] = useState('all');
  const [selectedLead, setSelectedLead] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const [leadsRes, statsRes] = await Promise.all([
        axios.get(`${API}/leads`),
        axios.get(`${API}/leads/stats/summary`)
      ]);
      setLeads(leadsRes.data);
      setStats(statsRes.data);
    } catch (error) {
      console.error('Error fetching data:', error);
      toast.error('Failed to load leads data');
    } finally {
      setIsLoading(false);
    }
  };

  const updateLeadStatus = async (leadId, newStatus) => {
    try {
      await axios.patch(`${API}/leads/${leadId}/status?status=${newStatus}`);
      setLeads(prev => prev.map(lead => 
        lead.id === leadId ? { ...lead, status: newStatus } : lead
      ));
      toast.success('Lead status updated');
      if (selectedLead?.id === leadId) {
        setSelectedLead(prev => ({ ...prev, status: newStatus }));
      }
    } catch (error) {
      console.error('Error updating status:', error);
      toast.error('Failed to update status');
    }
  };

  const deleteLead = async (leadId) => {
    if (!window.confirm('Are you sure you want to delete this lead?')) return;
    
    try {
      await axios.delete(`${API}/leads/${leadId}`);
      setLeads(prev => prev.filter(lead => lead.id !== leadId));
      setSelectedLead(null);
      toast.success('Lead deleted');
      fetchData(); // Refresh stats
    } catch (error) {
      console.error('Error deleting lead:', error);
      toast.error('Failed to delete lead');
    }
  };

  const filteredLeads = leads.filter(lead => {
    if (filter === 'all') return true;
    if (filter === 'buyers') return lead.lead_type === 'buyer';
    if (filter === 'sellers') return lead.lead_type === 'seller';
    return true;
  });

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="admin-page" data-testid="admin-dashboard">
      <header className="admin-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          <Link to="/" className="chat-logo" data-testid="admin-logo">
            <div className="chat-logo-icon">
              <Home size={20} />
            </div>
            <span className="chat-logo-text">Dave's Real Estate</span>
          </Link>
          <span style={{ color: '#636E72' }}>|</span>
          <h1 className="admin-title">Lead Dashboard</h1>
        </div>
        <Link to="/" style={{ 
          display: 'flex', 
          alignItems: 'center', 
          gap: '0.5rem',
          color: '#636E72',
          textDecoration: 'none',
          fontSize: '0.9rem'
        }} data-testid="admin-back-btn">
          <ArrowLeft size={18} />
          Back to Home
        </Link>
      </header>

      <div className="admin-content">
        {/* Stats Grid */}
        <div className="stats-grid" data-testid="stats-grid">
          <div className="stat-card" data-testid="stat-total">
            <div className="stat-label">Total Leads</div>
            <div className="stat-value">{stats.total}</div>
            <Users size={20} style={{ color: '#636E72', marginTop: '0.5rem' }} />
          </div>
          <div className="stat-card buyers" data-testid="stat-buyers">
            <div className="stat-label">Buyers</div>
            <div className="stat-value">{stats.buyers}</div>
            <TrendingUp size={20} style={{ color: '#8BA888', marginTop: '0.5rem' }} />
          </div>
          <div className="stat-card sellers" data-testid="stat-sellers">
            <div className="stat-label">Sellers</div>
            <div className="stat-value">{stats.sellers}</div>
            <Home size={20} style={{ color: '#C67B5C', marginTop: '0.5rem' }} />
          </div>
          <div className="stat-card" data-testid="stat-new">
            <div className="stat-label">New Leads</div>
            <div className="stat-value">{stats.new}</div>
            <UserPlus size={20} style={{ color: '#1565C0', marginTop: '0.5rem' }} />
          </div>
        </div>

        {/* Leads Table */}
        <div className="leads-section">
          <div className="leads-header">
            <h2 className="leads-title">All Leads</h2>
            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
              <div className="leads-filter">
                <button 
                  className={`filter-btn ${filter === 'all' ? 'active' : ''}`}
                  onClick={() => setFilter('all')}
                  data-testid="filter-all"
                >
                  All
                </button>
                <button 
                  className={`filter-btn ${filter === 'buyers' ? 'active' : ''}`}
                  onClick={() => setFilter('buyers')}
                  data-testid="filter-buyers"
                >
                  Buyers
                </button>
                <button 
                  className={`filter-btn ${filter === 'sellers' ? 'active' : ''}`}
                  onClick={() => setFilter('sellers')}
                  data-testid="filter-sellers"
                >
                  Sellers
                </button>
              </div>
              <button
                onClick={fetchData}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.5rem',
                  padding: '0.5rem 1rem',
                  borderRadius: '20px',
                  border: '1px solid #DFE6E9',
                  background: 'white',
                  cursor: 'pointer',
                  fontSize: '0.875rem'
                }}
                data-testid="refresh-btn"
              >
                <RefreshCw size={16} />
                Refresh
              </button>
            </div>
          </div>

          {isLoading ? (
            <div className="empty-state" data-testid="loading-state">
              <RefreshCw size={40} className="empty-icon" style={{ animation: 'spin 1s linear infinite' }} />
              <p>Loading leads...</p>
            </div>
          ) : filteredLeads.length === 0 ? (
            <div className="empty-state" data-testid="empty-state">
              <div className="empty-icon">📭</div>
              <p>No leads yet. Start chatting to collect leads!</p>
              <Link to="/chat" className="btn-primary" style={{ marginTop: '1rem' }}>
                Go to Chat
              </Link>
            </div>
          ) : (
            <table className="leads-table" data-testid="leads-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Type</th>
                  <th>Contact</th>
                  <th>Status</th>
                  <th>Date</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredLeads.map(lead => (
                  <tr key={lead.id} data-testid={`lead-row-${lead.id}`}>
                    <td style={{ fontWeight: 500 }}>{lead.name}</td>
                    <td>
                      <span className={`lead-type-badge ${lead.lead_type}`}>
                        {lead.lead_type}
                      </span>
                    </td>
                    <td>
                      <div style={{ fontSize: '0.875rem' }}>{lead.email}</div>
                      <div style={{ fontSize: '0.75rem', color: '#636E72' }}>{lead.phone}</div>
                    </td>
                    <td>
                      <span className={`lead-status ${lead.status}`}>
                        {lead.status}
                      </span>
                    </td>
                    <td style={{ fontSize: '0.875rem', color: '#636E72' }}>
                      {formatDate(lead.created_at)}
                    </td>
                    <td>
                      <div className="lead-actions">
                        <button 
                          className="action-btn" 
                          onClick={() => setSelectedLead(lead)}
                          title="View Details"
                          data-testid={`view-lead-${lead.id}`}
                        >
                          <Eye size={16} />
                        </button>
                        <button 
                          className="action-btn delete" 
                          onClick={() => deleteLead(lead.id)}
                          title="Delete Lead"
                          data-testid={`delete-lead-${lead.id}`}
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Lead Detail Modal */}
      <Dialog open={!!selectedLead} onOpenChange={() => setSelectedLead(null)}>
        <DialogContent className="sm:max-w-[500px]" data-testid="lead-detail-modal">
          <DialogHeader>
            <DialogTitle style={{ fontFamily: 'Manrope, sans-serif' }}>
              Lead Details
            </DialogTitle>
          </DialogHeader>
          
          {selectedLead && (
            <div style={{ marginTop: '1rem' }}>
              <div style={{ 
                display: 'flex', 
                justifyContent: 'space-between', 
                alignItems: 'center',
                marginBottom: '1.5rem' 
              }}>
                <div>
                  <h3 style={{ fontFamily: 'Manrope, sans-serif', fontSize: '1.25rem', margin: 0 }}>
                    {selectedLead.name}
                  </h3>
                  <span className={`lead-type-badge ${selectedLead.lead_type}`} style={{ marginTop: '0.5rem', display: 'inline-block' }}>
                    {selectedLead.lead_type}
                  </span>
                </div>
                <Select
                  value={selectedLead.status}
                  onValueChange={(value) => updateLeadStatus(selectedLead.id, value)}
                >
                  <SelectTrigger className="w-[140px]" data-testid="status-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="new">New</SelectItem>
                    <SelectItem value="contacted">Contacted</SelectItem>
                    <SelectItem value="converted">Converted</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="detail-grid">
                <DetailItem label="Email" value={selectedLead.email} />
                <DetailItem label="Phone" value={selectedLead.phone} />
                <DetailItem label="Preferred Contact" value={selectedLead.contact_preference || 'Not specified'} />
                
                {selectedLead.lead_type === 'buyer' && (
                  <>
                    <DetailItem label="Location" value={selectedLead.location} />
                    <DetailItem label="Price Range" value={selectedLead.price_range} />
                    <DetailItem label="Features Needed" value={selectedLead.features} />
                    <DetailItem label="Timeline" value={selectedLead.timeline} />
                    <DetailItem label="Financing" value={selectedLead.financing} />
                    <DetailItem label="Wishlist" value={selectedLead.wishlist} />
                  </>
                )}
                
                {selectedLead.lead_type === 'seller' && (
                  <>
                    <DetailItem label="Property Address" value={selectedLead.property_address} />
                    <DetailItem label="Property Type" value={selectedLead.property_type} />
                    <DetailItem label="Timeline" value={selectedLead.timeline} />
                    <DetailItem label="Features/Upgrades" value={selectedLead.seller_features} />
                    <DetailItem label="Concerns" value={selectedLead.concerns} />
                  </>
                )}
                
                <DetailItem label="Date Submitted" value={formatDate(selectedLead.created_at)} />
              </div>

              <div style={{ 
                marginTop: '1.5rem', 
                paddingTop: '1.5rem', 
                borderTop: '1px solid #DFE6E9',
                display: 'flex',
                gap: '0.75rem',
                justifyContent: 'flex-end'
              }}>
                <Button
                  variant="outline"
                  onClick={() => setSelectedLead(null)}
                  data-testid="close-modal-btn"
                >
                  Close
                </Button>
                <Button
                  variant="destructive"
                  onClick={() => deleteLead(selectedLead.id)}
                  data-testid="delete-modal-btn"
                >
                  <Trash2 size={16} style={{ marginRight: '0.5rem' }} />
                  Delete Lead
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};

const DetailItem = ({ label, value }) => (
  <div className="detail-item">
    <span className="detail-label">{label}</span>
    <span className="detail-value">{value || 'Not provided'}</span>
  </div>
);

export default AdminDashboard;
