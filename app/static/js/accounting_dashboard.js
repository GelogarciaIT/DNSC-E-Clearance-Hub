
document.addEventListener("DOMContentLoaded", () => {
    const recordsBody = document.getElementById("accountingTableBody");
    const searchInput = document.getElementById("studentSearch");
    const errorMessage = document.getElementById("dashboardError");

    const totalRecords = document.getElementById("totalRecords");
    const holdCount = document.getElementById("holdCount");
    const clearedCount = document.getElementById("clearedCount");
    const totalBalance = document.getElementById("totalBalance");

    let accountingRecords = [];

    async function apiRequest(url, options = {}) {
        const response = await fetch(url, options);

        const contentType = response.headers.get("content-type") || "";

        if (!contentType.includes("application/json")) {
            throw new Error("The server returned an unexpected response.");
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Request failed.");
        }

        return data;
    }

    function formatCurrency(amount) {
        return Number(amount).toLocaleString("en-PH", {
            style: "currency",
            currency: "PHP"
        });
    }

    function updateSummary() {
        totalRecords.textContent = accountingRecords.length;

        holdCount.textContent = accountingRecords.filter(
            record => record.clearance_status === "HOLD"
        ).length;

        clearedCount.textContent = accountingRecords.filter(
            record => record.clearance_status === "CLEARED"
        ).length;

        const balance = accountingRecords.reduce(
            (total, record) => total + Number(record.balance || 0),
            0
        );

        totalBalance.textContent = formatCurrency(balance);
    }

    function renderRecords(records) {
        recordsBody.replaceChildren();

        if (records.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 8;
            cell.textContent = "No Accounting records found.";

            row.appendChild(cell);
            recordsBody.appendChild(row);
            return;
        }

        records.forEach(record => {
            const row = document.createElement("tr");

            const studentName =
                `${record.first_name} ${record.last_name}`;

            const values = [
                record.student_no,
                studentName,
                record.program,
                formatCurrency(record.assessed),
                formatCurrency(record.paid),
                formatCurrency(record.balance),
                record.last_payment_date || "No payment yet"
            ];

            values.forEach((value, index) => {
                const cell = document.createElement("td");
                cell.textContent = value;

                if (index === 4) {
                    cell.classList.add("paid");
                }

                if (index === 5 && Number(record.balance) > 0) {
                    cell.classList.add("balance");
                }

                row.appendChild(cell);
            });

            const actionCell = document.createElement("td");
            const paymentButton = document.createElement("button");

            paymentButton.textContent = "Record Payment";
            paymentButton.className = "action-button";

            paymentButton.disabled =
                Number(record.balance) <= 0 ||
                record.student_status !== "ENROLLED";

            paymentButton.addEventListener("click", () => {
                recordPayment(record);
            });

            actionCell.appendChild(paymentButton);
            row.appendChild(actionCell);

            recordsBody.appendChild(row);
        });
    }

    async function loadAccountingRecords() {
        errorMessage.textContent = "";
        recordsBody.innerHTML = `
            <tr>
                <td colspan="8">Loading Accounting records...</td>
            </tr>
        `;

        try {
            const result = await apiRequest("/api/accounting/records");

            accountingRecords = result.data || [];

            updateSummary();
            renderRecords(accountingRecords);

        } catch (error) {
            errorMessage.textContent = error.message;

            recordsBody.innerHTML = `
                <tr>
                    <td colspan="8">Unable to load Accounting records.</td>
                </tr>
            `;
        }
    }

    async function recordPayment(record) {
        const remainingBalance = Number(record.balance);

        const amountInput = prompt(
            `Student: ${record.first_name} ${record.last_name}\n` +
            `Remaining Balance: ${formatCurrency(remainingBalance)}\n\n` +
            "Enter payment amount:"
        );

        if (amountInput === null) {
            return;
        }

        const amount = Number(amountInput);

        if (!Number.isFinite(amount) || amount <= 0) {
            alert("Enter a valid payment amount greater than zero.");
            return;
        }

        if (amount > remainingBalance) {
            alert("Payment cannot exceed the remaining balance.");
            return;
        }

        const today = new Date();
        const localDate = [
            today.getFullYear(),
            String(today.getMonth() + 1).padStart(2, "0"),
            String(today.getDate()).padStart(2, "0")
        ].join("-");

        const paymentDate = prompt(
            "Enter payment date (YYYY-MM-DD):",
            localDate
        );

        if (paymentDate === null) {
            return;
        }

        if (!/^\d{4}-\d{2}-\d{2}$/.test(paymentDate)) {
            alert("Use the YYYY-MM-DD date format.");
            return;
        }

        if (!confirm(
            `Record ${formatCurrency(amount)} payment for ` +
            `${record.first_name} ${record.last_name}?`
        )) {
            return;
        }

        try {
            const csrfResult = await apiRequest("/api/csrf-token");

            const result = await apiRequest(
                `/api/accounting/payments/${record.id}`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrfResult.csrf_token
                    },
                    body: JSON.stringify({
                        amount: amount,
                        payment_date: paymentDate
                    })
                }
            );

            alert(
                `${result.message}\n` +
                `New Balance: ${formatCurrency(result.new_balance)}`
            );

            await loadAccountingRecords();

        } catch (error) {
            alert("Payment failed: " + error.message);
        }
    }

    searchInput.addEventListener("input", () => {
        const searchValue = searchInput.value.toLowerCase().trim();

        const filteredRecords = accountingRecords.filter(record => {
            const studentName =
                `${record.first_name} ${record.last_name}`.toLowerCase();

            return (
                record.student_no.toLowerCase().includes(searchValue) ||
                studentName.includes(searchValue)
            );
        });

        renderRecords(filteredRecords);
    });

    loadAccountingRecords();
});
