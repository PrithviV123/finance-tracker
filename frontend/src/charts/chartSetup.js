// Register only the Chart.js pieces we use, once, at module load.
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from "chart.js";

ChartJS.register(
  ArcElement,
  BarElement,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Tooltip,
  Legend
);

ChartJS.defaults.color = "#8b97b4";
ChartJS.defaults.font.family =
  'Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
