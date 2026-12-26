
import { useEffect, useMemo, useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000/api/shipments";
const PAGE_LIMIT = 100;

function formatReason(reason) {
  if (!reason) return "Unknown";

  return reason
    .toLowerCase()
    .replaceAll("_", " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

function formatLanguage(language) {
  if (!language) return "Not specified";

  const languages = {
    en: "English",
    hi: "Hindi",
    hinglish: "Hinglish",
    ta: "Tamil",
  };

  return languages[language.toLowerCase()] || language;
}

function formatPayment(payment) {
  if (!payment) return "Unknown";

  const normalized = payment.toLowerCase();

  if (normalized === "cod") return "Cash on delivery";
  if (normalized === "prepaid") return "Prepaid";

  return payment;
}

function getAgeMinutes(timestamp, now) {
  if (!timestamp) return 0;

  const date = new Date(timestamp);

  if (Number.isNaN(date.getTime())) return 0;

  return Math.max(0, Math.floor((now - date.getTime()) / 60000));
}

function formatAge(timestamp, now) {
  if (!timestamp) return "—";

  const minutes = getAgeMinutes(timestamp, now);

  if (minutes < 60) {
    return `${minutes}m`;
  }

  const hours = Math.floor(minutes / 60);
  const remainingMinutes = minutes % 60;

  if (hours < 24) {
    return `${hours}h ${remainingMinutes}m`;
  }

  const days = Math.floor(hours / 24);
  const remainingHours = hours % 24;

  return `${days}d ${remainingHours}h`;
}

function mapShipment(record) {
  return {
    awb: record.awb,
    brand: record.company || "Unknown company",
    reason: formatReason(record.failure_reason),
    courierRemark: record.courier_remark || "No courier remark",
    amount: record.cod_amount,
    customer: record.customer_name || "Not available",
    city: null,
    pincode: null,
    attempt: record.attempt_number ?? "—",
    language: formatLanguage(record.preferred_language),
    payment: formatPayment(record.payment_mode),
    latestNdrAt: record.latest_ndr_at,
    optedOut: record.opted_out,
  };
}

function ShipmentDrawer({ shipment, onClose, now }) {
  if (!shipment) return null;

  const formattedAmount =
    shipment.amount !== null && shipment.amount !== undefined
      ? `₹${Number(shipment.amount).toLocaleString("en-IN")}`
      : "—";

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
            <h3>NDR RECORD</h3>

            <div className="detail-row">
              <span>Shipment age</span>
              <strong>{formatAge(shipment.latestNdrAt, now)}</strong>
            </div>

            <div className="detail-row">
              <span>Last failed attempt</span>
              <strong>
                {shipment.latestNdrAt
                  ? new Date(shipment.latestNdrAt).toLocaleString("en-IN")
                  : "Not available"}
              </strong>
            </div>

            <div className="detail-row">
              <span>Rescue opt-out</span>
              <strong>{shipment.optedOut ? "Yes" : "No"}</strong>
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
              <strong>{shipment.city || "—"}</strong>
            </div>

            <div className="detail-row">
              <span>Pincode</span>
              <strong>{shipment.pincode || "—"}</strong>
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
              <strong>{formattedAmount}</strong>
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
  const [shipments, setShipments] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retryCount, setRetryCount] = useState(0);

  const [selectedShipment, setSelectedShipment] = useState(null);
  const [search, setSearch] = useState("");
  const [companyFilter, setCompanyFilter] = useState("All");
  const [reasonFilter, setReasonFilter] = useState("All");
  const [sortOrder, setSortOrder] = useState("oldest");

  const [now, setNow] = useState(Date.now());

  // Fetch actual shipment records from the Dellivery backend.
  useEffect(() => {
    const controller = new AbortController();

    async function fetchShipments() {
      setLoading(true);
      setError("");

      try {
        const response = await fetch(
          `${API_URL}?limit=${PAGE_LIMIT}&offset=0`,
          { signal: controller.signal }
        );

        if (!response.ok) {
          throw new Error(
            `Backend returned HTTP ${response.status}`
          );
        }

        const data = await response.json();

        if (!Array.isArray(data.items)) {
          throw new Error("Invalid shipment data received from backend");
        }

        setShipments(data.items.map(mapShipment));
        setTotal(data.total ?? data.items.length);
      } catch (err) {
        if (err.name !== "AbortError") {
          console.error("Failed to fetch shipments:", err);
          setError(err.message || "Unable to connect to Dellivery API");
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    fetchShipments();

    return () => controller.abort();
  }, [retryCount]);

  // Refresh displayed shipment ages once per minute.
  useEffect(() => {
    const interval = setInterval(() => {
      setNow(Date.now());
    }, 60000);

    return () => clearInterval(interval);
  }, []);

  const companies = useMemo(
    () =>
      [...new Set(shipments.map((shipment) => shipment.brand))].sort(),
    [shipments]
  );

  const reasons = useMemo(
    () =>
      [...new Set(shipments.map((shipment) => shipment.reason))].sort(),
    [shipments]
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

        return matchesSearch && matchesCompany && matchesReason;
      })
      .sort((a, b) => {
        const ageA = getAgeMinutes(a.latestNdrAt, now);
        const ageB = getAgeMinutes(b.latestNdrAt, now);

        return sortOrder === "oldest"
          ? ageB - ageA
          : ageA - ageB;
      });
  }, [
    shipments,
    search,
    companyFilter,
    reasonFilter,
    sortOrder,
    now,
  ]);

  const codCount = shipments.filter(
    (shipment) => shipment.payment === "Cash on delivery"
  ).length;

  const prepaidCount = shipments.filter(
    (shipment) => shipment.payment === "Prepaid"
  ).length;

  const optedOutCount = shipments.filter(
    (shipment) => shipment.optedOut
  ).length;

  function clearFilters() {
    setSearch("");
    setCompanyFilter("All");
    setReasonFilter("All");
    setSortOrder("oldest");
  }

  function retryFetch() {
    setRetryCount((count) => count + 1);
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
            <span className="nav-count">{total}</span>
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
            <span>Backend connected</span>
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
            {loading ? "CONNECTING" : error ? "DISCONNECTED" : "API CONNECTED"}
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
              <strong>{loading ? "—" : total.toLocaleString("en-IN")}</strong>
              <small>Database records</small>
            </div>

            <div className="metric">
              <span className="metric-label">COD SHIPMENTS</span>
              <strong>{loading ? "—" : codCount}</strong>
              <small>Currently loaded page</small>
            </div>

            <div className="metric">
              <span className="metric-label">PREPAID</span>
              <strong>{loading ? "—" : prepaidCount}</strong>
              <small>Currently loaded page</small>
            </div>

            <div className="metric">
              <span className="metric-label">OPTED OUT</span>
              <strong>{loading ? "—" : optedOutCount}</strong>
              <small>Currently loaded page</small>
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
                value={sortOrder}
                onChange={(event) => setSortOrder(event.target.value)}
              >
                <option value="oldest">Oldest first</option>
                <option value="newest">Newest first</option>
              </select>
            </div>

            <div className="filter-summary">
              <span>
                Showing {filteredShipments.length} of {shipments.length} loaded
                shipments ({total} total in database)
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
                    <th />
                  </tr>
                </thead>

                <tbody>
                  {loading && (
                    <tr>
                      <td colSpan="5" className="empty-state">
                        Loading shipment records...
                      </td>
                    </tr>
                  )}

                  {!loading && error && (
                    <tr>
                      <td colSpan="5" className="empty-state">
                        <div>{error}</div>
                        <button
                          className="clear-filters"
                          onClick={retryFetch}
                        >
                          Retry connection
                        </button>
                      </td>
                    </tr>
                  )}

                  {!loading &&
                    !error &&
                    filteredShipments.map((shipment) => (
                      <tr
                        key={shipment.awb}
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
                            : shipment.payment === "Cash on delivery"
                              ? `COD · ₹${Number(
                                  shipment.amount ?? 0
                                ).toLocaleString("en-IN")}`
                              : shipment.payment}
                        </td>

                        <td className="mono-cell">
                          {formatAge(shipment.latestNdrAt, now)}
                        </td>

                        <td className="row-arrow">↗</td>
                      </tr>
                    ))}

                  {!loading &&
                    !error &&
                    filteredShipments.length === 0 && (
                      <tr>
                        <td colSpan="5" className="empty-state">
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
        now={now}
      />
    </div>
  );
}

export default App;
