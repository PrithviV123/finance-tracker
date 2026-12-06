import "./chartSetup.js";
import { Line } from "react-chartjs-2";

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

export default function MonthlyTrendChart({ months }) {
  if (!months || months.length === 0) {
    return <p className="empty">No data yet.</p>;
  }

  const chartData = {
    labels: months.map((m) => MONTHS[m.month - 1]),
    datasets: [
      {
        label: "Income",
        data: months.map((m) => m.income),
        borderColor: "#22c55e",
        backgroundColor: "rgba(34,197,94,0.15)",
        tension: 0.35,
        fill: true,
      },
      {
        label: "Expense",
        data: months.map((m) => m.expense),
        borderColor: "#f43f5e",
        backgroundColor: "rgba(244,63,94,0.15)",
        tension: 0.35,
        fill: true,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: "index", intersect: false },
    plugins: {
      legend: { position: "top", labels: { boxWidth: 12, padding: 16 } },
      tooltip: {
        callbacks: {
          label: (ctx) => ` ${ctx.dataset.label}: $${ctx.parsed.y.toLocaleString()}`,
        },
      },
    },
    scales: {
      y: {
        grid: { color: "rgba(255,255,255,0.05)" },
        ticks: { callback: (v) => `$${v.toLocaleString()}` },
      },
      x: { grid: { display: false } },
    },
  };

  return (
    <div style={{ height: 280 }}>
      <Line data={chartData} options={options} />
    </div>
  );
}
