import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useParams, Link } from 'react-router-dom';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000';

function IncidentDetail() {
  const { id } = useParams();
  const [workItem, setWorkItem] = useState(null);
  const [signals, setSignals] = useState([]);
  const [rcaForm, setRcaForm] = useState({
    root_cause_category: '',
    fix_applied: '',
    prevention_steps: ''
  });
  const [dates, setDates] = useState({ start: '', end: '' });

  useEffect(() => {
    const fetchIncident = async () => {
      try {
        const response = await axios.get(`${API_BASE}/work-items/${id}`);
        setWorkItem(response.data.work_item);
        setSignals(response.data.signals);
        
        // Format dates for datetime-local input
        const formatDate = (dateStr) => {
          if (!dateStr) return '';
          const d = new Date(dateStr);
          return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
        };
        
        setDates({
          start: formatDate(response.data.work_item.start_time),
          end: formatDate(response.data.work_item.end_time)
        });

        if (response.data.work_item.rca) {
          setRcaForm(response.data.work_item.rca);
        }
      } catch (error) {
        console.error('Error fetching incident:', error);
      }
    };

    fetchIncident();
  }, [id]);

  const handleStateChange = async (newState) => {
    try {
      await axios.put(`${API_BASE}/work-items/${id}`, { state: newState });
      setWorkItem({ ...workItem, state: newState });
      if (newState === 'RESOLVED') {
         // Re-fetch to get updated end_time
         const response = await axios.get(`${API_BASE}/work-items/${id}`);
         setWorkItem(response.data.work_item);
      }
    } catch (error) {
      alert(error.response?.data?.detail || 'Error updating state');
      console.error('Error updating state:', error);
    }
  };

  const handleRcaSubmit = async (e) => {
    e.preventDefault();
    try {
      await axios.put(`${API_BASE}/work-items/${id}`, { rca: rcaForm });
      alert('RCA updated successfully');
    } catch (error) {
      alert(error.response?.data?.detail || 'Error submitting RCA');
      console.error('Error submitting RCA:', error);
    }
  };

  if (!workItem) return <div className="container">Loading incident data...</div>;

  return (
    <div className="container">
      <div className="header-bar">
        <div>
          <Link to="/" style={{display: 'inline-block', marginBottom: '1rem'}}>&larr; Back to Dashboard</Link>
          <h1>Incident #{workItem.id}</h1>
        </div>
        <div style={{textAlign: 'right'}}>
          <span className={`severity-${workItem.severity}`}>{workItem.severity}</span>
          <span className="pill" style={{marginLeft: '1rem'}}>{workItem.state}</span>
        </div>
      </div>

      <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem'}}>
        <div>
          <div className="card">
            <h3>Details</h3>
            <div style={{marginBottom: '1rem'}}>
              <strong style={{color: 'var(--text-muted)'}}>Component ID:</strong><br/>
              {workItem.component_id}
            </div>
            {workItem.mttr && (
              <div style={{marginBottom: '1rem'}}>
                <strong style={{color: 'var(--text-muted)'}}>MTTR:</strong><br/>
                {Math.round(workItem.mttr)} seconds
              </div>
            )}
            
            <h4 style={{marginTop: '2rem'}}>Actions</h4>
            <div style={{display: 'flex', gap: '0.5rem', flexWrap: 'wrap'}}>
              <button className="btn btn-outline" onClick={() => handleStateChange('OPEN')} disabled={workItem.state === 'OPEN'}>Open</button>
              <button className="btn btn-outline" onClick={() => handleStateChange('INVESTIGATING')} disabled={workItem.state === 'INVESTIGATING'}>Investigating</button>
              <button className="btn btn-outline" onClick={() => handleStateChange('RESOLVED')} disabled={workItem.state === 'RESOLVED'}>Resolved</button>
              <button className="btn btn-outline" onClick={() => handleStateChange('CLOSED')} disabled={workItem.state === 'CLOSED'} style={{borderColor: 'var(--success)'}}>Close Incident</button>
            </div>
          </div>

          <div className="card">
            <h3>Signals ({signals.length})</h3>
            <div style={{maxHeight: '400px', overflowY: 'auto', paddingRight: '1rem'}}>
              {signals.map(signal => (
                <div key={signal.id} style={{padding: '0.75rem', background: 'rgba(255,255,255,0.05)', borderRadius: '6px', marginBottom: '0.5rem'}}>
                  <div style={{fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.25rem'}}>
                    {new Date(signal.timestamp).toLocaleString()}
                  </div>
                  <div>{signal.error_message}</div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div>
          <div className="card">
            <h3>Root Cause Analysis (RCA)</h3>
            <form onSubmit={handleRcaSubmit}>
              <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem'}}>
                <div className="form-group">
                  <label>Incident Start</label>
                  <input type="datetime-local" className="form-control" value={dates.start} readOnly />
                </div>
                <div className="form-group">
                  <label>Incident End</label>
                  <input type="datetime-local" className="form-control" value={dates.end} readOnly />
                </div>
              </div>

              <div className="form-group">
                <label>Root Cause Category</label>
                <select 
                  className="form-control"
                  value={rcaForm.root_cause_category}
                  onChange={(e) => setRcaForm({ ...rcaForm, root_cause_category: e.target.value })}
                  required
                >
                  <option value="">Select Category...</option>
                  <option value="Infrastructure">Infrastructure</option>
                  <option value="Application Bug">Application Bug</option>
                  <option value="Database">Database</option>
                  <option value="Network">Network</option>
                  <option value="Third-party">Third-party Service</option>
                </select>
              </div>

              <div className="form-group">
                <label>Fix Applied</label>
                <textarea
                  className="form-control"
                  placeholder="Describe the immediate fix applied..."
                  value={rcaForm.fix_applied}
                  onChange={(e) => setRcaForm({ ...rcaForm, fix_applied: e.target.value })}
                  required
                />
              </div>

              <div className="form-group">
                <label>Prevention Steps</label>
                <textarea
                  className="form-control"
                  placeholder="What steps will prevent this from happening again?"
                  value={rcaForm.prevention_steps}
                  onChange={(e) => setRcaForm({ ...rcaForm, prevention_steps: e.target.value })}
                  required
                />
              </div>

              <button type="submit" className="btn" style={{width: '100%', marginTop: '1rem'}}>
                Save RCA
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}

export default IncidentDetail;