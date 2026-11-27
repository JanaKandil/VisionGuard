import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, categoryName } from "../api.js";
import { ErrorBox, PageHeader, Stat } from "../components.jsx";

const COLORS = { pass: "#2f6b4f", reject: "#9b2c2c", minor: "#b8893f", severe: "#5e1a1a", line: "#1f2933" };

function ChartCard({ title, children }) {
  return (
    <div className="card chart-card">
      <h3>{title}</h3>
      <div className="chart">
        <ResponsiveContainer width="100%" height="100%">
          {children}
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.dashboard().then(setStats).catch((err) => setError(err.message));
  }, []);

  if (error) return <ErrorBox message={error} />;
  if (!stats) return <p className="empty">Loading…</p>;

  const decisions = [
    { name: "Pass", value: stats.passed, color: COLORS.pass },
    { name: "Reject · minor", value: stats.minor, color: COLORS.minor },
    { name: "Reject · severe", value: stats.severe, color: COLORS.severe },
  ].filter((d) => d.value > 0);

  const byCategory = stats.by_category.map((c) => ({ ...c, name: categoryName(c.category) }));

  return (
    <>
      <PageHeader title="Dashboard" subtitle="Quality-control statistics from all saved inspections." />

      <div className="stats-row">
        <Stat label="Inspections" value={stats.total} />
        <Stat label="Passed" value={stats.passed} tone="pass" />
        <Stat label="Rejected" value={stats.rejected} tone="reject" />
        <Stat label="Pass rate" value={`${stats.pass_rate}%`} />
        <Stat label="Avg. affected area" value={`${stats.avg_affected_area}%`} hint="rejected products only" />
      </div>

      {stats.total === 0 ? (
        <div className="card">
          <p className="empty">No inspections yet. Charts appear after the first inspection.</p>
        </div>
      ) : (
        <div className="chart-grid">
          <ChartCard title="Decisions">
            <PieChart>
              <Pie data={decisions} dataKey="value" nameKey="name" innerRadius="55%" outerRadius="85%" paddingAngle={2}>
                {decisions.map((d) => (
                  <Cell key={d.name} fill={d.color} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ChartCard>

          <ChartCard title="Inspections per day">
            <LineChart data={stats.by_day}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="day" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="total" name="Total" stroke={COLORS.line} strokeWidth={2} />
              <Line type="monotone" dataKey="rejected" name="Rejected" stroke={COLORS.reject} strokeWidth={2} />
            </LineChart>
          </ChartCard>

          <ChartCard title="Results by product">
            <BarChart data={byCategory}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} interval={0} angle={-30} textAnchor="end" height={60} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="passed" name="Pass" stackId="a" fill={COLORS.pass} />
              <Bar dataKey="rejected" name="Reject" stackId="a" fill={COLORS.reject} />
            </BarChart>
          </ChartCard>
        </div>
      )}
    </>
  );
}
