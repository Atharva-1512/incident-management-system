import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Link } from 'react-router-dom';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000';

function Dashboard() {
  const [workItems, setWorkItems] = useState([]);

  useEffect(() => {
    const fetchWorkItems = async () => {
      try {
        const response = await axios.get(`${API_BASE}/work-items`);
        setWorkItems(response.data);
      } catch (error) {
        console.error('Error fetching work items:', error);
      }
    };

    fetchWorkItems();
    const interval = setInterval(fetchWorkItems, 5000);
    return () => clearInterval(interval);
  }, []);

  const sortedItems = workItems.sort((a, b) => {
    const severityOrder = { P0: 0, P1: 1, P2: 2 };
    return severityOrder[a.severity] - severityOrder[b.severity];
  });

  return (
    <div className="container">
      <div className="header-bar">
        <h1>Incident Dashboard</h1>
        <span className="pill" style={{background: 'rgba(59,130,246,0.2)', color: 'var(--primary)'}}>
          Live System Status
        </span>
      </div>
      
      <div className="incident-list">
        {sortedItems.length === 0 ? (
          <div className="card" style={{textAlign: 'center', padding: '3rem'}}>
            <h3 style={{color: 'var(--text-muted)'}}>All clear! No active incidents.</h3>
          </div>
        ) : (
          sortedItems.map(item => (
            <div className="card card-hover" key={item.id}>
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <div>
                  <h3 style={{marginBottom: '0.5rem'}}>
                    <Link to={`/incident/${item.id}`} style={{color: 'var(--text-main)'}}>
                      {item.component_id}
                    </Link>
                  </h3>
                  <div style={{display: 'flex', gap: '1rem', fontSize: '0.9rem'}}>
                    <span className={`severity-${item.severity}`}>{item.severity}</span>
                    <span className="pill">{item.state}</span>
                    <span style={{color: 'var(--text-muted)'}}>
                      {new Date(item.start_time).toLocaleString()}
                    </span>
                  </div>
                </div>
                <Link to={`/incident/${item.id}`} className="btn btn-outline">
                  View Details
                </Link>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default Dashboard;