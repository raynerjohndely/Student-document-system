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
          backgroundColor: ['#08756d', '#a11964', '#d9a72e', '#64748b', '#63a59b', '#b91c1c'],
          borderColor: chart.type === 'line' ? '#08756d' : '#fff',
        }],
      },
      options: { maintainAspectRatio: false, plugins: { legend: { display: chart.type === 'doughnut' } } },
    });
  });
}
