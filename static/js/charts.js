// SentinelBank AI - Chart.js Visualizations (Enterprise Banking Palette)

function renderDashboardCharts(data) {
    if (!window.Chart) {
        console.warn("Chart.js not loaded.");
        return;
    }

    Chart.defaults.font.family = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
    Chart.defaults.color = "#5F6368";
    Chart.defaults.borderColor = "#E8EAED";

    // 1. Transaction Volume & Flagged Trend Chart
    const trendCtx = document.getElementById('trendChart');
    if (trendCtx && data.trend_chart) {
        new Chart(trendCtx, {
            type: 'line',
            data: {
                labels: data.trend_chart.labels,
                datasets: [
                    {
                        label: 'Total Ingested Volume',
                        data: data.trend_chart.totals,
                        borderColor: '#4285F4', // Professional Blue
                        backgroundColor: 'rgba(66, 133, 244, 0.08)',
                        borderWidth: 2,
                        tension: 0.25,
                        fill: true,
                        pointBackgroundColor: '#4285F4',
                        pointRadius: 3,
                        pointHoverRadius: 5
                    },
                    {
                        label: 'Suspicious / Flagged',
                        data: data.trend_chart.flagged,
                        borderColor: '#D93025', // Fraud Alert Red
                        backgroundColor: 'rgba(217, 48, 37, 0.12)',
                        borderWidth: 2,
                        tension: 0.25,
                        fill: true,
                        pointBackgroundColor: '#D93025',
                        pointRadius: 3,
                        pointHoverRadius: 5
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false
                },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            boxWidth: 12,
                            boxHeight: 12,
                            usePointStyle: true,
                            font: { size: 12, weight: '500' }
                        }
                    },
                    tooltip: {
                        backgroundColor: '#0B2545',
                        titleFont: { size: 13, weight: '600' },
                        bodyFont: { size: 12 },
                        padding: 10,
                        cornerRadius: 6
                    }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { font: { size: 11 } }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: { precision: 0, font: { size: 11 } }
                    }
                }
            }
        });
    }

    // 2. Channel Distribution (Doughnut)
    const channelCtx = document.getElementById('channelChart');
    if (channelCtx && data.channel_chart) {
        new Chart(channelCtx, {
            type: 'doughnut',
            data: {
                labels: data.channel_chart.labels,
                datasets: [{
                    data: data.channel_chart.counts,
                    backgroundColor: [
                        '#4285F4', // Professional Blue (Online)
                        '#123B5D', // Navy Blue (POS)
                        '#188038', // Success Green (Mobile App)
                        '#F9AB00'  // Amber (ATM)
                    ],
                    borderWidth: 2,
                    borderColor: '#FFFFFF'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            boxWidth: 10,
                            boxHeight: 10,
                            usePointStyle: true,
                            font: { size: 11 }
                        }
                    },
                    tooltip: {
                        backgroundColor: '#0B2545',
                        cornerRadius: 6
                    }
                },
                cutout: '70%'
            }
        });
    }

    // 3. Category Breakdown (Horizontal Bar)
    const categoryCtx = document.getElementById('categoryChart');
    if (categoryCtx && data.category_chart) {
        new Chart(categoryCtx, {
            type: 'bar',
            data: {
                labels: data.category_chart.labels,
                datasets: [
                    {
                        label: 'Total Transactions',
                        data: data.category_chart.counts,
                        backgroundColor: '#B2C7DE',
                        borderRadius: 4
                    },
                    {
                        label: 'Flagged Anomalies',
                        data: data.category_chart.flagged,
                        backgroundColor: '#D93025',
                        borderRadius: 4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y',
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            boxWidth: 12,
                            boxHeight: 12,
                            font: { size: 11 }
                        }
                    },
                    tooltip: {
                        backgroundColor: '#0B2545',
                        cornerRadius: 6
                    }
                },
                scales: {
                    x: {
                        beginAtZero: true,
                        ticks: { font: { size: 11 } }
                    },
                    y: {
                        ticks: { font: { size: 11 } }
                    }
                }
            }
        });
    }

    // 4. Risk Score Distribution (Histogram)
    const riskCtx = document.getElementById('riskChart');
    if (riskCtx && data.risk_distribution) {
        new Chart(riskCtx, {
            type: 'bar',
            data: {
                labels: ['Low Risk (<30%)', 'Medium Risk (30-65%)', 'High Risk (65-85%)', 'Critical Alert (>85%)'],
                datasets: [{
                    label: 'Transaction Count',
                    data: [
                        data.risk_distribution.low,
                        data.risk_distribution.moderate,
                        data.risk_distribution.high,
                        data.risk_distribution.critical
                    ],
                    backgroundColor: [
                        '#188038', // Green - Low Risk
                        '#F9AB00', // Amber - Medium Risk
                        '#E37400', // Dark Amber - High Risk
                        '#D93025'  // Red - Critical Alert
                    ],
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#0B2545',
                        cornerRadius: 6
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { font: { size: 11 } }
                    },
                    x: {
                        ticks: { font: { size: 11 } }
                    }
                }
            }
        });
    }
}
