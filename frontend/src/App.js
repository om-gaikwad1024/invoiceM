import React, { useState, useEffect } from "react";
import "./App.css";

const API_BASE = "http://localhost:5000/api";

const InvoiceDashboard = () => {
  const [passengers, setPassengers] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [summary, setSummary] = useState({});
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState({});
  const [flaggedItems, setFlaggedItems] = useState(new Set());

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [passengersRes, invoicesRes, summaryRes] = await Promise.all([
        fetch(`${API_BASE}/passengers`),
        fetch(`${API_BASE}/invoices`),
        fetch(`${API_BASE}/summary`),
      ]);

      setPassengers(await passengersRes.json());
      setInvoices(await invoicesRes.json());
      setSummary(await summaryRes.json());
      setLoading(false);
    } catch (error) {
      console.error("Error fetching data:", error);
      setLoading(false);
    }
  };

  const downloadInvoice = async (ticketNumber) => {
    setActionLoading((prev) => ({
      ...prev,
      [`download_${ticketNumber}`]: true,
    }));

    try {
      const response = await fetch(`${API_BASE}/download/${ticketNumber}`, {
        method: "POST",
      });

      if (response.ok) {
        await fetchData();
      } else {
        const error = await response.json();
        alert(`Download failed: ${error.message}`);
      }
    } catch (error) {
      alert(`Download error: ${error.message}`);
    }

    setActionLoading((prev) => ({
      ...prev,
      [`download_${ticketNumber}`]: false,
    }));
  };


  // Add these to your existing useState declarations
const [highValueInvoices, setHighValueInvoices] = useState([]);
const [highValueData, setHighValueData] = useState({});
const [threshold, setThreshold] = useState(20000);

// Add this function to your component
const fetchHighValueInvoices = async () => {
  try {
    const response = await fetch(`${API_BASE}/high-value-invoices?threshold=${threshold}`);
    const data = await response.json();
    setHighValueData(data);
    setHighValueInvoices(data.invoices);
  } catch (error) {
    console.error('Error fetching high-value invoices:', error);
  }
};

// Update your useEffect to also fetch high-value invoices
useEffect(() => {
  fetchData();
  fetchHighValueInvoices();
}, []);

  const parseInvoice = async (ticketNumber) => {
    setActionLoading((prev) => ({ ...prev, [`parse_${ticketNumber}`]: true }));

    try {
      const response = await fetch(`${API_BASE}/parse/${ticketNumber}`, {
        method: "POST",
      });

      if (response.ok) {
        await fetchData();
      } else {
        const error = await response.json();
        alert(`Parse failed: ${error.message}`);
      }
    } catch (error) {
      alert(`Parse error: ${error.message}`);
    }

    setActionLoading((prev) => ({ ...prev, [`parse_${ticketNumber}`]: false }));
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case "success":
        return <span className="status-icon success">✓</span>;
      case "failed":
        return <span className="status-icon failed">✗</span>;
      case "downloading":
      case "parsing":
        return <span className="status-icon loading">⟳</span>;
      default:
        return <span className="status-icon pending">○</span>;
    }
  };

  const toggleFlag = (ticketNumber) => {
    const newFlagged = new Set(flaggedItems);
    if (newFlagged.has(ticketNumber)) {
      newFlagged.delete(ticketNumber);
    } else {
      newFlagged.add(ticketNumber);
    }
    setFlaggedItems(newFlagged);
  };

  if (loading) {
    return (
      <div className="loading-container">
        <div className="loading-content">
          <span className="status-icon loading">⟳</span>
          <p>Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <div className="container">
        {/* Header */}
        <div className="header">
          <h1>Invoice Management Dashboard</h1>
          <p>Manage passenger invoice downloads and parsing</p>
        </div>

        {/* Summary Cards */}
        <div className="summary-grid">
          <div className="summary-card">
            <h3>Total Passengers</h3>
            <p className="summary-number">{summary.total_passengers || 0}</p>
          </div>
          <div className="summary-card">
            <h3>Downloaded</h3>
            <p className="summary-number green">{summary.downloaded || 0}</p>
          </div>
          <div className="summary-card">
            <h3>Parsed</h3>
            <p className="summary-number blue">{summary.parsed || 0}</p>
          </div>
          <div className="summary-card">
            <h3>Total Amount</h3>
            <p className="summary-number purple">
              ₹{summary.total_amount?.toLocaleString() || 0}
            </p>
          </div>
        </div>

        {/* Passenger Records Table */}
        <div className="table-container">
          <div className="table-header">
            <h2>Passenger Records</h2>
          </div>
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Passenger</th>
                  <th>Ticket Number</th>
                  <th>Download Status</th>
                  <th>Parse Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {passengers.map((passenger) => (
                  <tr
                    key={passenger.ticket_number}
                    className={
                      flaggedItems.has(passenger.ticket_number) ? "flagged" : ""
                    }
                  >
                    <td>
                      <div className="passenger-name">
                        {passenger.passenger.first_name}{" "}
                        {passenger.passenger.last_name}
                      </div>
                    </td>
                    <td>{passenger.ticket_number}</td>
                    <td>
                      <div className="status-cell">
                        {getStatusIcon(passenger.download_status)}
                        <span
                          className={`status-text ${passenger.download_status}`}
                        >
                          {passenger.download_status}
                        </span>
                      </div>
                      {passenger.download_status === "failed" &&
                        passenger.error_message && (
                          <p className="error-message">
                            {passenger.error_message}
                          </p>
                        )}
                    </td>
                    <td>
                      <div className="status-cell">
                        {getStatusIcon(passenger.parse_status)}
                        <span
                          className={`status-text ${passenger.parse_status}`}
                        >
                          {passenger.parse_status}
                        </span>
                      </div>
                      {passenger.parse_status === "failed" &&
                        passenger.error_message && (
                          <p className="error-message">
                            {passenger.error_message}
                          </p>
                        )}
                    </td>
                    <td>
                      <div className="action-buttons">
                        <button
                          onClick={() =>
                            downloadInvoice(passenger.ticket_number)
                          }
                          disabled={
                            actionLoading[
                              `download_${passenger.ticket_number}`
                            ] || passenger.download_status === "downloading"
                          }
                          className="btn btn-primary"
                        >
                          {actionLoading[`download_${passenger.ticket_number}`]
                            ? "⟳"
                            : "↓"}{" "}
                          Download
                        </button>
                        <button
                          onClick={() => parseInvoice(passenger.ticket_number)}
                          disabled={
                            passenger.download_status !== "success" ||
                            actionLoading[`parse_${passenger.ticket_number}`] ||
                            passenger.parse_status === "parsing"
                          }
                          className="btn btn-success"
                        >
                          {actionLoading[`parse_${passenger.ticket_number}`]
                            ? "⟳"
                            : "📄"}{" "}
                          Parse
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        {/* Detailed Summary Section */}
        <div className="table-container">
          <div className="table-header">
            <h2>Summary Report</h2>
          </div>
          <div className="summary-details">
            <div className="summary-row">
              <div className="summary-item">
                <h4>Processing Status</h4>
                <div className="status-breakdown">
                  <div className="status-item">
                    <span className="status-dot pending"></span>
                    <span>
                      Pending Downloads:{" "}
                      {summary.total_passengers - summary.downloaded}
                    </span>
                  </div>
                  <div className="status-item">
                    <span className="status-dot success"></span>
                    <span>Downloaded: {summary.downloaded}</span>
                  </div>
                  <div className="status-item">
                    <span className="status-dot blue"></span>
                    <span>Parsed: {summary.parsed}</span>
                  </div>
                </div>
              </div>

              {summary.airline_totals &&
                Object.keys(summary.airline_totals).length > 0 && (
                  <div className="summary-item">
                    <h4>Airline-wise Breakdown</h4>
                    <div className="airline-breakdown">
                      {Object.entries(summary.airline_totals).map(
                        ([airline, amount]) => (
                          <div key={airline} className="airline-item">
                            <span className="airline-name">{airline}</span>
                            <span className="airline-amount">
                              ₹{amount.toLocaleString()}
                            </span>
                          </div>
                        )
                      )}
                    </div>
                  </div>
                )}

              <div className="summary-item">
                <h4>Financial Summary</h4>
                <div className="financial-stats">
                  <div className="stat-item">
                    <span className="stat-label">Total Invoices:</span>
                    <span className="stat-value">{invoices.length}</span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-label">Total Amount:</span>
                    <span className="stat-value amount">
                      ₹{summary.total_amount?.toLocaleString() || 0}
                    </span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-label">Average per Invoice:</span>
                    <span className="stat-value">
                      ₹
                      {invoices.length > 0
                        ? Math.round(
                            summary.total_amount / invoices.length
                          ).toLocaleString()
                        : 0}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
        {/* High-Value Invoices Section (Bonus Feature) */}
<div className="table-container">
  <div className="table-header">
    <h2>High-Value Invoices</h2>
    <div className="threshold-controls">
      <label htmlFor="threshold">Threshold: ₹</label>
      <input
        id="threshold"
        type="number"
        value={threshold}
        onChange={(e) => setThreshold(e.target.value)}
        className="threshold-input"
        min="1000"
        step="1000"
      />
      <button onClick={fetchHighValueInvoices} className="btn btn-primary">
        Apply Filter
      </button>
    </div>
  </div>
  
  {highValueInvoices.length === 0 ? (
    <div className="empty-state">
      No high-value invoices found above ₹{threshold?.toLocaleString() || '20,000'} threshold.
    </div>
  ) : (
    <>
      <div className="high-value-summary">
        <div className="summary-stat">
          <span className="stat-label">Count:</span>
          <span className="stat-value">{highValueData.count}</span>
        </div>
        <div className="summary-stat">
          <span className="stat-label">Total Value:</span>
          <span className="stat-value amount">₹{highValueData.total_value?.toLocaleString()}</span>
        </div>
        <div className="summary-stat">
          <span className="stat-label">Threshold:</span>
          <span className="stat-value">₹{highValueData.threshold?.toLocaleString()}</span>
        </div>
      </div>
      
      <div className="table-wrapper">
        <table className="data-table high-value-table">
          <thead>
            <tr>
              <th>Invoice No</th>
              <th>Passenger</th>
              <th>Date</th>
              <th>Airline</th>
              <th>Amount</th>
              <th>GSTIN</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {highValueInvoices.map((invoice, index) => (
              <tr key={index} className="high-value-row">
                <td className="invoice-number">{invoice.invoice_number}</td>
                <td className="passenger-name">{invoice.passenger_name}</td>
                <td>{invoice.date}</td>
                <td>{invoice.airline}</td>
                <td className="amount high-value-amount">₹{invoice.amount_numeric.toLocaleString()}</td>
                <td>{invoice.gstin}</td>
                <td>
                  <a
                    href={`${API_BASE}/pdf/${invoice.ticket_number}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-link"
                  >
                    👁 Open PDF
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )}
</div>

        {/* Parsed Invoices Table */}
        <div className="table-container">
          <div className="table-header">
            <h2>Parsed Invoices</h2>
          </div>
          {invoices.length === 0 ? (
            <div className="empty-state">
              No invoices parsed yet. Download and parse passenger records to
              see invoices here.
            </div>
          ) : (
            <div className="table-wrapper">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Invoice No</th>
                    <th>Date</th>
                    <th>Airline</th>
                    <th>Amount</th>
                    <th>GSTIN</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {invoices.map((invoice, index) => (
                    <tr
                      key={index}
                      className={
                        flaggedItems.has(invoice.ticket_number) ? "flagged" : ""
                      }
                    >
                      <td className="invoice-number">
                        {invoice.invoice_number}
                      </td>
                      <td>{invoice.date}</td>
                      <td>{invoice.airline}</td>
                      <td className="amount">₹{invoice.amount}</td>
                      <td>{invoice.gstin}</td>
                      <td>
                        <span className="status-badge success">✓ Success</span>
                      </td>
                      <td>
                        <div className="action-buttons">
                          <button
                            onClick={() => toggleFlag(invoice.ticket_number)}
                            className={`btn btn-flag ${
                              flaggedItems.has(invoice.ticket_number)
                                ? "flagged"
                                : ""
                            }`}
                          >
                            🏳{" "}
                            {flaggedItems.has(invoice.ticket_number)
                              ? "Flagged"
                              : "Flag"}
                          </button>
                          <a
                            href={`${API_BASE}/pdf/${invoice.ticket_number}`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="btn btn-link"
                          >
                            👁 Open PDF
                          </a>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default InvoiceDashboard;
