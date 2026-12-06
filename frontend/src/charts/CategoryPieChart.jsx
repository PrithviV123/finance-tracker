import "./chartSetup.js";
import { Doughnut } from "react-chartjs-2";

export default function CategoryPieChart({ data }) {
  if (!data || data.length === 0) {
    return <p className="empty">No spending recorded for this period.</p>;
  }

  const chartData = {
    labels: data.map((d) => d.category),
    datasets: [
      {
        data: data.map((d) => d.total),
        backgroundColor: data.map((d) => d.color || "#6366f1"),
        borderColor: "#121a2e",
        borderWidth: 2,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    cutout: "62%",
    plugins: {
      legend: { position: "right", labels: { boxWidth: 12, padding: 14 } },
      tooltip: {
        callbacks: {
          label: (ctx) => ` ${ctx.label}: $${ctx.parsed.toLocaleString()}`,
        },
      },
    },
  };

  return (
    <div style={{ height: 280 }}>
      <Doughnut data={chartData} options={options} />
    </div>
  );
}
