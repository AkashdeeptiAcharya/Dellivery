
import { useMemo, useState } from "react";
import "./App.css";

const shipments = [
  {
    id: "1",
    awb: "DLV827C100000",
    brand: "Wakefit",
    reason: "Customer unreachable",
    courierRemark: "Phone switched off, no answer at door",
    amount: 399,
    age: "2h 14m",
    ageMinutes: 134,
    status: "Awaiting contact",
    customer: "Customer 001",
    city: "Mumbai",
    pincode: "400013",
    attempt: 2,
    language: "English",
    payment: "Cash on delivery",
  },
  {
    id: "2",
    awb: "DLV827C100001",
    brand: "Plum",
    reason: "COD not ready",
    courierRemark: "Customer unable to arrange cash",
    amount: 649,
    age: "3h 08m",
    ageMinutes: 188,
    status: "Awaiting contact",
    customer: "Customer 002",
    city: "Pune",
    pincode: "411001",
    attempt: 1,
    language: "Hinglish",
    payment: "Cash on delivery",
  },
  {
    id: "3",
    awb: "DLV827C100002",
    brand: "Wakefit",
    reason: "Address issue",
    courierRemark: "Address could not be located",
    amount: 0,
    age: "5h 32m",
    ageMinutes: 332,
    status: "Needs review",
    customer: "Customer 003",
    city: "Bengaluru",
    pincode: "560001",
    attempt: 2,
    language: "English",
    payment: "Prepaid",
  },
  {
    id: "4",
    awb: "DLV827C100003",
    brand: "boAt",
    reason: "Customer unreachable",
    courierRemark: "No response to delivery calls",
    amount: 1299,
    age: "6h 41m",
    ageMinutes: 401,
    status: "Awaiting contact",
    customer: "Customer 004",
    city: "Delhi",
    pincode: "110001",
    attempt: 1,
    language: "Hindi",
    payment: "Cash on delivery",
  },
  {
    id: "5",
    awb: "DLV827C100004",
    brand: "Wakefit",
    reason: "Customer refused",
    courierRemark: "Customer declined the delivery",
    amount: 0,
    age: "1d 02h",
    ageMinutes: 1560,
    status: "Escalated",
    customer: "Customer 005",
    city: "Hyderabad",
    pincode: "500001",
    attempt: 2,
    language: "English",
    payment: "Prepaid",
  },
];

function Status({ status }) {
  const className = status.toLowerCase().replaceAll(" ", "-");

  return <span className={`status status-${className}`}>{status}</span>;
}

function ShipmentDrawer({ shipment, onClose }) {
  if (!shipment) return null;

  return (
    <>
      <div className="drawer-backdrop" onClick={onClose} />

      <aside className="shipment-drawer">
        <header className="drawer-header">
          <div className="drawer-title">
            <div className="drawer-company">{shipment.brand}</div>
            <h2 className="drawer-awb">{shipment.awb}</h2>
          </div>

          <button
            className="drawer-close"
            onClick={onClose}
            aria-label="Close shipment details"
          >
            ×
          </button>
        </header>

        <div className="drawer-body">
          <section className="detail-group">
            <h3>SHIPMENT STATUS</h3>
            <Status status={shipment.status} />

            <div className="detail-row">
              <span>Shipment age</span>
              <strong>{shipment.age}</strong>
            </div>
          </section>

          <section className="detail-group">
            <h3>DELIVERY EXCEPTION</h3>
            <div className="detail-row">
              <span>Failure reason</span>
              <strong>{shipment.reason}</strong>
            </div>
            <div className="detail-row">
              <span>Courier remark</span>
              <strong>{shipment.courierRemark}</strong>
            </div>
            <div className="detail-row">
              <span>Delivery attempt</span>
              <strong>{shipment.attempt}</strong>
            </div>
          </section>

          <section className="detail-group">
            <h3>CUSTOMER & DELIVERY</h3>
            <div className="detail-row">
              <span>Customer</span>
              <strong>{shipment.customer}</strong>
            </div>
            <div className="detail-row">
              <span>City</span>
              <strong>{shipment.city}</strong>
            </div>
            <div className="detail-row">
              <span>Pincode</span>
              <strong>{shipment.pincode}</strong>
            </div>
            <div className="detail-row">
              <span>Language</span>
              <strong>{shipment.language}</strong>
            </div>
          </section>

          <section className="detail-group">
            <h3>PAYMENT</h3>
            <div className="detail-row">
              <span>Payment mode</span>
              <strong>{shipment.payment}</strong>
            </div>
            <div className="detail-row">
              <span>COD amount</span>
              <strong>
                {shipment.amount > 0
                  ? `₹${shipment.amount.toLocaleString("en-IN")}`
                  : "—"}
              </strong>
            </div>
          </section>

          <section className="detail-group">
            <h3>SHIPMENT TIMELINE</h3>
            <div className="timeline-entry">
              <span className="timeline-dot" />
              <div>
                <strong>Delivery attempt failed</strong>
                <small>{shipment.reason}</small>
              </div>
            </div>
            <div className="timeline-entry">
              <span className="timeline-dot pending" />
              <div>
                <strong>NDR awaiting resolution</strong>
                <small>Pending customer contact</small>
              </div>
            </div>
          </section>

          <button className="conversation-button" disabled>
            OPEN CONVERSATION — COMING SOON
          </button>
        </div>
      </aside>
    </>
  );
}

function App() {
  const [selectedShipment, setSelectedShipment] = useState(null);
  const [search, setSearch] = useState("");
  const [companyFilter, setCompanyFilter] = useState("All");
  const [reasonFilter, setReasonFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [sortOrder, setSortOrder] = useState("oldest");

  const companies = useMemo(
    () => [...new Set(shipments.map((shipment) => shipment.brand))].sort(),
    []
  );

  const reasons = useMemo(
    () => [...new Set(shipments.map((shipment) => shipment.reason))].sort(),
    []
  );

  const filteredShipments = useMemo(() => {
    const query = search.trim().toLowerCase();

    return shipments
      .filter((shipment) => {
        const matchesSearch =
          shipment.awb.toLowerCase().includes(query) ||
          shipment.brand.toLowerCase().includes(query) ||
          shipment.customer.toLowerCase().includes(query) ||
          shipment.reason.toLowerCase().includes(query);

        const matchesCompany =
          companyFilter === "All" || shipment.brand === companyFilter;

        const matchesReason =
          reasonFilter === "All" || shipment.reason === reasonFilter;

        const matchesStatus =
          statusFilter === "All" || shipment.status === statusFilter;

        return (
          matchesSearch &&
          matchesCompany &&
          matchesReason &&
          matchesStatus
        );
      })
      .sort((a, b) =>
        sortOrder === "oldest"
          ? b.ageMinutes - a.ageMinutes
          : a.ageMinutes - b.ageMinutes
      );
  }, [search, companyFilter, reasonFilter, statusFilter, sortOrder]);

  function clearFilters() {
    setSearch("");
    setCompanyFilter("All");
    setReasonFilter("All");
    setStatusFilter("All");
    setSortOrder("oldest");
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-mark">
          <span className="brand-symbol">D</span>
          <span>DELLIVERY</span>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-section-label">WORKSPACE</div>

          <a className="nav-item active" href="#overview">
            <span className="nav-indicator" />
            Overview
          </a>

          <a className="nav-item" href="#ndr-queue">
            <span className="nav-indicator" />
            NDR queue
            <span className="nav-count">24</span>
          </a>

          <a className="nav-item" href="#conversations">
            <span className="nav-indicator" />
            Conversations
          </a>

          <a className="nav-item" href="#interventions">
            <span className="nav-indicator" />
            Interventions
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="connection">
            <span className="connection-dot" />
            <span>TMS connected</span>
          </div>

          <div className="operator">
            <div className="operator-avatar">OP</div>
            <div>
              <strong>Operator</strong>
              <small>Operations team</small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
          <div className="topbar-label">NDR MANAGEMENT</div>
          <div className="topbar-connection">
            <span className="connection-dot" />
            CONNECTED
          </div>
        </header>

        <div className="page-content">
          <section className="page-heading">
            <div className="eyebrow">OPERATIONS / EXCEPTIONS</div>
            <h1>
              Failed deliveries.
              <br />
              <span>Second chances.</span>
            </h1>
            <p>
              Review failed delivery attempts and manage their resolution.
            </p>
          </section>

          <section className="metrics-grid" aria-label="NDR metrics">
            <div className="metric">
              <span className="metric-label">TOTAL SHIPMENTS</span>
              <strong>1,998</strong>
              <small>Sandbox shipment records</small>
            </div>
            <div className="metric">
              <span className="metric-label">OPEN NDRs</span>
              <strong>24</strong>
              <small>Illustrative queue count</small>
            </div>
            <div className="metric">
              <span className="metric-label">RESOLVED</span>
              <strong>—</strong>
              <small>Awaiting live data</small>
            </div>
            <div className="metric">
              <span className="metric-label">NEEDS REVIEW</span>
              <strong>03</strong>
              <small>Illustrative count</small>
            </div>
          </section>

          <section className="queue-section" id="ndr-queue">
            <div className="queue-heading">
              <div>
                <div className="eyebrow">DELIVERY EXCEPTIONS</div>
                <h2>NDR queue</h2>
              </div>
              <span className="queue-total">
                {filteredShipments.length} SHIPMENTS
              </span>
            </div>

            <div className="queue-controls">
              <input
                className="search-input"
                type="search"
                placeholder="Search AWB, company, customer or reason..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />

              <select
                className="filter-select"
                value={companyFilter}
                onChange={(event) => setCompanyFilter(event.target.value)}
              >
                <option value="All">All companies</option>
                {companies.map((company) => (
                  <option key={company} value={company}>
                    {company}
                  </option>
                ))}
              </select>

              <select
                className="filter-select"
                value={reasonFilter}
                onChange={(event) => setReasonFilter(event.target.value)}
              >
                <option value="All">All failure reasons</option>
                {reasons.map((reason) => (
                  <option key={reason} value={reason}>
                    {reason}
                  </option>
                ))}
              </select>

              <select
                className="filter-select"
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
              >
                <option value="All">All statuses</option>
                <option value="Awaiting contact">Awaiting contact</option>
                <option value="Needs review">Needs review</option>
                <option value="Escalated">Escalated</option>
              </select>

              <select
                className="filter-select"
                value={sortOrder}
                onChange={(event) => setSortOrder(event.target.value)}
              >
                <option value="oldest">Oldest first</option>
                <option value="newest">Newest first</option>
              </select>
            </div>

            <div className="filter-summary">
              <span>
                Showing {filteredShipments.length} of {shipments.length} sample
                shipments
              </span>
              <button className="clear-filters" onClick={clearFilters}>
                Clear filters
              </button>
            </div>

            <div className="table-wrap">
              <table className="shipment-table">
                <thead>
                  <tr>
                    <th>SHIPMENT</th>
                    <th>FAILURE REASON</th>
                    <th>PAYMENT</th>
                    <th>AGE</th>
                    <th>STATUS</th>
                    <th />
                  </tr>
                </thead>

                <tbody>
                  {filteredShipments.map((shipment) => (
                    <tr
                      key={shipment.id}
                      className="shipment-row"
                      onClick={() => setSelectedShipment(shipment)}
                    >
                      <td>
                        <div className="shipment-identity">
                          <strong>{shipment.awb}</strong>
                          <span>{shipment.brand}</span>
                        </div>
                      </td>

                      <td>{shipment.reason}</td>

                      <td>
                        {shipment.payment === "Prepaid"
                          ? "Prepaid"
                          : `COD · ₹${shipment.amount.toLocaleString("en-IN")}`}
                      </td>

                      <td className="mono-cell">{shipment.age}</td>

                      <td>
                        <Status status={shipment.status} />
                      </td>

                      <td className="row-arrow">↗</td>
                    </tr>
                  ))}

                  {filteredShipments.length === 0 && (
                    <tr>
                      <td colSpan="6" className="empty-state">
                        No shipments match these filters.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </main>

      <ShipmentDrawer
        shipment={selectedShipment}
        onClose={() => setSelectedShipment(null)}
      />
    </div>
  );
}

export default App;
