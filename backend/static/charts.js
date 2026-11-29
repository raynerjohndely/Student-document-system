const source = document.getElementById('chart-data');
if (source && typeof Chart !== 'undefined') {
  const charts = JSON.parse(source.textContent);
  document.querySelectorAll('.chart canvas').forEach((canvas, index) => {
    const chart = charts[index];
    new Chart(canvas, {
      type: chart.type,
      data: {
        labels: chart.data.map(([label]) => label),
        datasets: [{
          data: chart.data.map(([, count]) => count),
          backgroundColor: ['#2563eb','#64748b','#f59e0b','#7c3aed','#059669','#dc2626'],
          borderColor: chart.type === 'line' ? '#2563eb' : '#fff',
        }],
      },
      options: { maintainAspectRatio: false, plugins: { legend: { display: chart.type === 'doughnut' } } },
    });
  });
}
