const API_BASE_URL = "http://127.0.0.1:8000";

const apiStatusBadge = document.getElementById("apiStatusBadge");
const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const fileLabel = document.getElementById("fileLabel");
const analyzeForm = document.getElementById("analyzeForm");
const submitBtn = document.getElementById("submitBtn");
const errorBox = document.getElementById("errorBox");
const resultsSection = document.getElementById("resultsSection");

let barChartInstance = null;
let pieChartInstance = null;

// Check backend API health on page load
async function checkApiHealth() {
  try {
    const res = await fetch(`${API_BASE_URL}/health`);
    if (res.ok) {
      apiStatusBadge.innerHTML = `<span class="w-2 h-2 rounded-full bg-emerald-400"></span> الـ API متصل وجاهز`;
      apiStatusBadge.classList.add("border-emerald-500/40", "text-emerald-300");
    } else {
      throw new Error("Bad response");
    }
  } catch {
    apiStatusBadge.innerHTML = `<span class="w-2 h-2 rounded-full bg-rose-400"></span> الـ API غير متصل (شغل السيرفر الأول)`;
    apiStatusBadge.classList.add("border-rose-500/40", "text-rose-300");
  }
}
checkApiHealth();

// Drag & Drop handlers
dropZone.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", () => {
  if (fileInput.files.length > 0) {
    fileLabel.textContent = `تم اختيار: ${fileInput.files[0].name}`;
  }
});

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("dragover");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("dragover");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("dragover");
  if (e.dataTransfer.files.length > 0) {
    fileInput.files = e.dataTransfer.files;
    fileLabel.textContent = `تم اختيار: ${e.dataTransfer.files[0].name}`;
  }
});

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
}

function hideError() {
  errorBox.classList.add("hidden");
}

// Form submission
analyzeForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideError();

  if (!fileInput.files || fileInput.files.length === 0) {
    showError("من فضلك اختر ملف CSV أو Excel أولاً.");
    return;
  }

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  formData.append("question", document.getElementById("questionInput").value.trim());

  submitBtn.disabled = true;
  submitBtn.innerHTML = `<span>جاري تحليل البيانات...</span>`;

  try {
    const response = await fetch(`${API_BASE_URL}/analyze`, {
      method: "POST",
      body: formData,
    });
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "حدث خطأ غير متوقع أثناء التحليل.");
    }

    renderDashboard(data);
  } catch (err) {
    showError(err.message || "تعذر الاتصال بالسيرفر. تأكد إن الـ Backend شغال على port 8000.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.innerHTML = `<span>تحليل البيانات الآن</span>`;
  }
});

function renderDashboard(data) {
  resultsSection.classList.remove("hidden");

  // Agent Answer
  const agentCard = document.getElementById("agentAnswerCard");
  if (data.agent_answer) {
    document.getElementById("agentAnswerText").textContent = data.agent_answer;
    agentCard.classList.remove("hidden");
  } else {
    agentCard.classList.add("hidden");
  }

  // KPIs
  document.getElementById("kpiRows").textContent = data.overview.rows.toLocaleString();
  document.getElementById("kpiCols").textContent = data.overview.columns;
  document.getElementById("kpiQuality").textContent = `${data.overview.quality_score}%`;
  document.getElementById("kpiMissing").textContent = data.overview.missing_values_total.toLocaleString();

  // Insights
  const insightsList = document.getElementById("insightsList");
  insightsList.innerHTML = "";
  (data.insights || []).forEach((item) => {
    const li = document.createElement("li");
    li.className = "flex items-start gap-2 bg-slate-950/60 border border-slate-800 rounded-xl p-3";
    li.innerHTML = `<span class="text-cyan-400 font-bold mt-0.5">•</span><span>${item}</span>`;
    insightsList.appendChild(li);
  });

  // Charts
  renderCharts(data.charts || {});

  // Numeric Summary Table
  const numBody = document.getElementById("numericTableBody");
  numBody.innerHTML = "";
  const numSummary = data.numeric_summary || {};
  const numKeys = Object.keys(numSummary);
  if (numKeys.length === 0) {
    numBody.innerHTML = `<tr><td colspan="7" class="py-4 text-center text-slate-500">لا توجد أعمدة رقمية في هذا الملف</td></tr>`;
  } else {
    numKeys.forEach((col) => {
      const s = numSummary[col];
      const tr = document.createElement("tr");
      tr.className = "hover:bg-slate-800/40";
      tr.innerHTML = `
        <td class="py-2.5 px-3 font-bold text-indigo-300">${col}</td>
        <td class="py-2.5 px-3">${s.mean ?? "-"}</td>
        <td class="py-2.5 px-3">${s.median ?? "-"}</td>
        <td class="py-2.5 px-3">${s.min ?? "-"}</td>
        <td class="py-2.5 px-3">${s.max ?? "-"}</td>
        <td class="py-2.5 px-3">${s.sum ?? "-"}</td>
        <td class="py-2.5 px-3 ${s.outliers > 0 ? "text-amber-400 font-bold" : "text-slate-400"}">${s.outliers}</td>
      `;
      numBody.appendChild(tr);
    });
  }

  // Preview Table
  const prevHead = document.getElementById("previewHead");
  const prevBody = document.getElementById("previewBody");
  const cols = data.preview?.columns || [];
  const rows = data.preview?.rows || [];

  prevHead.innerHTML = `<tr>${cols.map((c) => `<th class="py-2.5 px-3 whitespace-nowrap">${c}</th>`).join("")}</tr>`;
  prevBody.innerHTML = rows
    .map(
      (r) =>
        `<tr class="hover:bg-slate-800/40">${cols
          .map((c) => `<td class="py-2 px-3 whitespace-nowrap">${r[c] ?? "<span class='text-slate-600'>null</span>"}</td>`)
          .join("")}</tr>`
    )
    .join("");

  resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function renderCharts(charts) {
  if (barChartInstance) barChartInstance.destroy();
  if (pieChartInstance) pieChartInstance.destroy();

  if (charts.bar) {
    document.getElementById("barChartTitle").textContent = charts.bar.title;
    const ctxBar = document.getElementById("barChart").getContext("2d");
    barChartInstance = new Chart(ctxBar, {
      type: "bar",
      data: {
        labels: charts.bar.labels,
        datasets: [
          {
            label: charts.bar.value_column,
            data: charts.bar.values,
            backgroundColor: "rgba(99, 102, 241, 0.75)",
            borderColor: "rgba(34, 211, 238, 1)",
            borderWidth: 1,
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: "#94a3b8" }, grid: { display: false } },
          y: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.1)" } },
        },
      },
    });
  }

  if (charts.pie) {
    document.getElementById("pieChartTitle").textContent = charts.pie.title;
    const ctxPie = document.getElementById("pieChart").getContext("2d");
    pieChartInstance = new Chart(ctxPie, {
      type: "doughnut",
      data: {
        labels: charts.pie.labels,
        datasets: [
          {
            data: charts.pie.values,
            backgroundColor: ["#6366f1", "#22d3ee", "#10b981", "#f59e0b", "#f43f5e", "#a855f7"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { color: "#cbd5e1", font: { size: 11 } } },
        },
      },
    });
  }
}
