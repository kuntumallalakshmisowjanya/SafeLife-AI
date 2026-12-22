import {
  Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

const COLORS = ["#38bdf8", "#818cf8", "#f472b6", "#fbbf24", "#4ade80", "#fb7185"];

export default function AnalyticsChart({ title, data, kind = "line", dataKey = "count", categoryKey = "date" }) {
  return (
    <section className="admin-chart-card">
      <h2>{title}</h2>
      {!data?.length ? <div className="admin-chart-empty">No database records for this period.</div> : (
        <div className="admin-chart">
          <ResponsiveContainer width="100%" height="100%">
            {kind === "pie" ? (
              <PieChart>
                <Pie data={data} dataKey={dataKey} nameKey={categoryKey} outerRadius={92} label>
                  {data.map((entry, index) => <Cell key={`${entry[categoryKey]}-${index}`} fill={COLORS[index % COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            ) : kind === "bar" ? (
              <BarChart data={data}>
                <CartesianGrid stroke="#24364d" strokeDasharray="3 3" />
                <XAxis dataKey={categoryKey} stroke="#8da0b7" />
                <YAxis allowDecimals={false} stroke="#8da0b7" />
                <Tooltip />
                <Bar dataKey={dataKey} fill="#38bdf8" radius={[5, 5, 0, 0]} />
              </BarChart>
            ) : (
              <LineChart data={data}>
                <CartesianGrid stroke="#24364d" strokeDasharray="3 3" />
                <XAxis dataKey={categoryKey} stroke="#8da0b7" />
                <YAxis allowDecimals={false} stroke="#8da0b7" />
                <Tooltip />
                <Line type="monotone" dataKey={dataKey} stroke="#38bdf8" strokeWidth={3} dot={false} />
              </LineChart>
            )}
          </ResponsiveContainer>
        </div>
      )}
    </section>
  );
}
