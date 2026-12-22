document.addEventListener("DOMContentLoaded", function () {

    const dataElement = document.getElementById(
        "financial-chart-data"
    );

    if (!dataElement) {
        return;
    }

    if (typeof Chart === "undefined") {

        document.getElementById(
            "chart-status"
        ).hidden = false;

        return;
    }

    const chartData = JSON.parse(
        dataElement.textContent
    );

    // Format currency

    const currency = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    });

    // Monthly bar chart

    const monthlyCanvas = document.getElementById(
        "monthlyChart"
    );

    if (monthlyCanvas) {

        new Chart(monthlyCanvas, {

            type: "bar",

            data: {

                labels: chartData.monthly.labels,

                datasets: [

                    {
                        label: "Income",
                        data: chartData.monthly.income,
                        backgroundColor: "#26966f",
                        borderRadius: 5
                    },

                    {
                        label: "Expenses",
                        data: chartData.monthly.expenses,
                        backgroundColor: "#d76d6d",
                        borderRadius: 5
                    }

                ]

            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                scales: {

                    y: {

                        beginAtZero: true,

                        ticks: {

                            callback: function (value) {
                                return "₹" + value.toLocaleString("en-IN");
                            }

                        }

                    }

                },

                plugins: {

                    tooltip: {

                        callbacks: {

                            label: function (context) {

                                return context.dataset.label
                                    + ": "
                                    + currency.format(context.parsed.y);

                            }

                        }

                    }

                }

            }

        });

    }

    // Expense doughnut chart

    const expenseCanvas = document.getElementById(
        "expenseChart"
    );

    if (expenseCanvas) {

        const colors = [
            "#527eb6",
            "#399a87",
            "#dfb365",
            "#9882bf",
            "#d97c7c",
            "#8095a9",
            "#e49a57",
            "#2e9caa"
        ];

        new Chart(expenseCanvas, {

            type: "doughnut",

            data: {

                labels: chartData.categories.labels,

                datasets: [

                    {
                        data: chartData.categories.amounts,

                        backgroundColor:
                            chartData.categories.labels.map(
                                (_, index) =>
                                    colors[index % colors.length]
                            ),

                        borderWidth: 2,

                        borderColor: "#ffffff",

                        hoverOffset: 6
                    }

                ]

            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                cutout: "65%",

                plugins: {

                    legend: {
                        position: "bottom"
                    },

                    tooltip: {

                        callbacks: {

                            label: function (context) {

                                return context.label
                                    + ": "
                                    + currency.format(context.parsed);

                            }

                        }

                    }

                }

            }

        });

    }

});