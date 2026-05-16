/* static/admin/js/dashboard_charts.js */

document.addEventListener('DOMContentLoaded', function () {
    // Shared Color Palette
    const colors = {
        primary: '#6366F1',   // Indigo
        secondary: '#8B5CF6', // Violet
        success: '#10B981',   // Emerald
        warning: '#F59E0B',   // Amber
        info: '#3B82F6',      // Blue
        danger: '#EF4444',    // Red
        pink: '#EC4899'       // Pink
    };

    // Sales Trends Chart (Line with Gradient)
    const salesCtx = document.getElementById('salesChart').getContext('2d');
    const salesData = JSON.parse(document.getElementById('salesData').textContent);

    const salesGradient = salesCtx.createLinearGradient(0, 0, 0, 400);
    salesGradient.addColorStop(0, 'rgba(99, 102, 241, 0.2)');
    salesGradient.addColorStop(1, 'rgba(99, 102, 241, 0)');

    new Chart(salesCtx, {
        type: 'line',
        data: {
            labels: salesData.map(d => d.date),
            datasets: [{
                label: 'Revenue',
                data: salesData.map(d => d.sales),
                borderColor: colors.primary,
                backgroundColor: salesGradient,
                borderWidth: 3,
                pointBackgroundColor: colors.primary,
                pointBorderColor: '#fff',
                pointHoverRadius: 6,
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1e293b',
                    padding: 12,
                    titleFont: { size: 14 },
                    bodyFont: { size: 14 }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(0, 0, 0, 0.05)' }
                },
                x: {
                    grid: { display: false }
                }
            },
            animation: {
                duration: 2000,
                easing: 'easeInOutQuart'
            }
        }
    });

    // Inventory Distribution Chart (Doughnut with Vibrant Colors)
    const invCtx = document.getElementById('inventoryChart').getContext('2d');
    const invData = JSON.parse(document.getElementById('inventoryData').textContent);

    new Chart(invCtx, {
        type: 'doughnut',
        data: {
            labels: invData.map(d => d.name),
            datasets: [{
                data: invData.map(d => d.count),
                backgroundColor: [
                    colors.primary, colors.success, colors.warning,
                    colors.info, colors.pink, colors.secondary
                ],
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '65%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        usePointStyle: true,
                        padding: 20
                    }
                }
            }
        }
    });

    // Order Status Chart (Bar with Modern Colors)
    const orderCtx = document.getElementById('orderChart').getContext('2d');
    const orderData = JSON.parse(document.getElementById('orderStatusData').textContent);

    const statusColors = {
        'pending': colors.warning,
        'confirmed': colors.info,
        'processing': colors.secondary,
        'shipped': colors.primary,
        'delivered': colors.success,
        'cancelled': colors.danger,
        'refunded': colors.pink
    };

    new Chart(orderCtx, {
        type: 'bar',
        data: {
            labels: Object.keys(orderData).map(k => k.charAt(0).toUpperCase() + k.slice(1)),
            datasets: [{
                label: 'Orders',
                data: Object.values(orderData),
                backgroundColor: Object.keys(orderData).map(k => statusColors[k.toLowerCase()] || colors.primary),
                borderRadius: 8,
                barThickness: 25
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(0, 0, 0, 0.05)' },
                    ticks: { precision: 0 }
                },
                x: {
                    grid: { display: false }
                }
            }
        }
    });
});
