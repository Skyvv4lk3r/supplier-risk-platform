"use strict";

/**
 * Return true when a list contains at least one non-zero value.
 *
 * @param {number[]} values
 * @returns {boolean}
 */
function hasChartData(values) {
    return Array.isArray(values)
        && values.some((value) => Number(value) > 0);
}

/**
 * Hide an unused canvas and display its empty state.
 *
 * @param {string} canvasId
 * @param {string} emptyStateId
 */
function showEmptyState(canvasId, emptyStateId) {
    const canvas = document.getElementById(canvasId);
    const emptyState = document.getElementById(emptyStateId);

    if (canvas) {
        canvas.classList.add("d-none");
    }

    if (emptyState) {
        emptyState.classList.remove("d-none");
    }
}

/**
 * Build the dashboard charts from server-rendered JSON.
 */
function initializeDashboardCharts() {
    const dataElement = document.getElementById(
        "dashboardChartData"
    );

    if (!dataElement) {
        return;
    }

    if (typeof Chart === "undefined") {
        console.error(
            "Chart.js is unavailable. Dashboard charts were not rendered."
        );
        return;
    }

    let dashboardData;

    try {
        dashboardData = JSON.parse(
            dataElement.textContent
        );
    } catch (error) {
        console.error(
            "Dashboard chart data could not be parsed.",
            error
        );
        return;
    }

    const commonLegendOptions = {
        position: "bottom",
        labels: {
            usePointStyle: true,
            boxWidth: 10,
            padding: 18,
        },
    };

    const riskData = dashboardData.risk_distribution;

    if (
        riskData
        && hasChartData(riskData.values)
        && document.getElementById("riskDistributionChart")
    ) {
        new Chart(
            document.getElementById(
                "riskDistributionChart"
            ),
            {
                type: "doughnut",
                data: {
                    labels: riskData.labels,
                    datasets: [
                        {
                            data: riskData.values,
                            backgroundColor: [
                                "#198754",
                                "#f0ad4e",
                                "#dc3545",
                            ],
                            borderWidth: 0,
                            hoverOffset: 5,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "68%",
                    plugins: {
                        legend: commonLegendOptions,
                        tooltip: {
                            callbacks: {
                                label(context) {
                                    return `${context.label}: ${context.raw} suppliers`;
                                },
                            },
                        },
                    },
                },
            }
        );
    } else {
        showEmptyState(
            "riskDistributionChart",
            "riskDistributionEmpty"
        );
    }

    const statusData = (
        dashboardData.order_status_distribution
    );

    if (
        statusData
        && hasChartData(statusData.values)
        && document.getElementById("orderStatusChart")
    ) {
        new Chart(
            document.getElementById(
                "orderStatusChart"
            ),
            {
                type: "bar",
                data: {
                    labels: statusData.labels,
                    datasets: [
                        {
                            label: "Purchase orders",
                            data: statusData.values,
                            backgroundColor: [
                                "#2456a6",
                                "#f0ad4e",
                                "#6c757d",
                            ],
                            borderRadius: 6,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                precision: 0,
                            },
                            grid: {
                                color: "rgba(0, 0, 0, 0.06)",
                            },
                        },
                        x: {
                            grid: {
                                display: false,
                            },
                        },
                    },
                    plugins: {
                        legend: {
                            display: false,
                        },
                    },
                },
            }
        );
    } else {
        showEmptyState(
            "orderStatusChart",
            "orderStatusEmpty"
        );
    }

    const trendData = (
        dashboardData.monthly_on_time_trend
    );

    if (
        trendData
        && hasChartData(trendData.values)
        && document.getElementById("onTimeTrendChart")
    ) {
        new Chart(
            document.getElementById(
                "onTimeTrendChart"
            ),
            {
                type: "line",
                data: {
                    labels: trendData.labels,
                    datasets: [
                        {
                            label: "On-time delivery rate",
                            data: trendData.values,
                            borderColor: "#2456a6",
                            backgroundColor: "rgba(36, 86, 166, 0.12)",
                            fill: true,
                            tension: 0.3,
                            pointRadius: 2,
                            pointHoverRadius: 5,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: {
                        intersect: false,
                        mode: "index",
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100,
                            ticks: {
                                callback(value) {
                                    return `${value}%`;
                                },
                            },
                            grid: {
                                color: "rgba(0, 0, 0, 0.06)",
                            },
                        },
                        x: {
                            ticks: {
                                maxRotation: 45,
                                minRotation: 45,
                            },
                            grid: {
                                display: false,
                            },
                        },
                    },
                    plugins: {
                        legend: commonLegendOptions,
                        tooltip: {
                            callbacks: {
                                label(context) {
                                    const index = context.dataIndex;
                                    const completed = (
                                        trendData.completed_counts[
                                            index
                                        ]
                                    );

                                    return [
                                        `On-time: ${context.raw}%`,
                                        `Completed orders: ${completed}`,
                                    ];
                                },
                            },
                        },
                    },
                },
            }
        );
    } else {
        showEmptyState(
            "onTimeTrendChart",
            "onTimeTrendEmpty"
        );
    }
}

document.addEventListener(
    "DOMContentLoaded",
    initializeDashboardCharts
);

/**
 * Build the supplier-detail monthly delivery chart.
 */
function initializeSupplierTrendChart() {
    const dataElement = document.getElementById(
        "supplierTrendData"
    );

    if (!dataElement) {
        return;
    }

    if (typeof Chart === "undefined") {
        console.error(
            "Chart.js is unavailable for the supplier trend."
        );
        return;
    }

    let trendData;

    try {
        trendData = JSON.parse(
            dataElement.textContent
        );
    } catch (error) {
        console.error(
            "Supplier trend data could not be parsed.",
            error
        );
        return;
    }

    const chartElement = document.getElementById(
        "supplierTrendChart"
    );

    if (
        !chartElement
        || !trendData
        || !hasChartData(trendData.completed_counts)
    ) {
        showEmptyState(
            "supplierTrendChart",
            "supplierTrendEmpty"
        );
        return;
    }

    new Chart(
        chartElement,
        {
            type: "line",
            data: {
                labels: trendData.labels,
                datasets: [
                    {
                        label: "On-time delivery rate",
                        data: trendData.values,
                        borderColor: "#2456a6",
                        backgroundColor:
                            "rgba(36, 86, 166, 0.12)",
                        fill: true,
                        tension: 0.3,
                        pointRadius: 3,
                        pointHoverRadius: 6,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: "index",
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            callback(value) {
                                return `${value}%`;
                            },
                        },
                    },
                    x: {
                        grid: {
                            display: false,
                        },
                    },
                },
                plugins: {
                    legend: {
                        position: "bottom",
                    },
                    tooltip: {
                        callbacks: {
                            label(context) {
                                const index = context.dataIndex;

                                return [
                                    `On-time: ${context.raw}%`,
                                    `Completed orders: ${
                                        trendData.completed_counts[
                                            index
                                        ]
                                    }`,
                                ];
                            },
                        },
                    },
                },
            },
        }
    );
}

document.addEventListener(
    "DOMContentLoaded",
    initializeSupplierTrendChart
);