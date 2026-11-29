
document.addEventListener("DOMContentLoaded", () => {
    const totalRecords = document.getElementById("totalRecords");
    const holdCount = document.getElementById("holdCount");
    const clearedCount = document.getElementById("clearedCount");
    const searchInput = document.getElementById("studentSearch");
    const tableBody = document.getElementById("libraryTableBody");
    const dashboardError = document.getElementById("dashboardError");

    let libraryRecords = [];

    async function apiRequest(url, options = {}) {
        const response = await fetch(url, options);

        const contentType = response.headers.get("content-type") || "";

        if (!contentType.includes("application/json")) {
            throw new Error(
                `Server returned an unexpected response (HTTP ${response.status}).`
            );
        }

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Request failed.");
        }

        return data;
    }

    async function loadLibraryRecords() {
        dashboardError.textContent = "";
        tableBody.innerHTML = `
            <tr>
                <td colspan="7">Loading Library records...</td>
            </tr>
        `;

        try {
            const result = await apiRequest("/api/library/records");

            libraryRecords = result.data || [];

            updateSummary();
            renderTable(libraryRecords);

        } catch (error) {
            dashboardError.textContent = error.message;

            tableBody.innerHTML = `
                <tr>
                    <td colspan="7">Unable to load Library records.</td>
                </tr>
            `;
        }
    }

    function updateSummary() {
        totalRecords.textContent = libraryRecords.length;

        holdCount.textContent = libraryRecords.filter(
            record => record.clearance_status === "HOLD"
        ).length;

        clearedCount.textContent = libraryRecords.filter(
            record => record.clearance_status === "CLEARED"
        ).length;
    }

    function renderTable(records) {
        tableBody.replaceChildren();

        if (records.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 7;
            cell.textContent = "No Library records found.";

            row.appendChild(cell);
            tableBody.appendChild(row);
            return;
        }

        records.forEach(record => {
            const row = document.createElement("tr");

            const values = [
                record.student_no,
                `${record.first_name} ${record.last_name}`,
                record.program || "N/A",
                record.unreturned_books,
                `₱${Number(record.unpaid_fines).toFixed(2)}`
            ];

            values.forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            const statusCell = document.createElement("td");
            const status = document.createElement("span");

            status.textContent = record.clearance_status;
            status.className = "status " +
                record.clearance_status.toLowerCase();

            statusCell.appendChild(status);
            row.appendChild(statusCell);

            const actionCell = document.createElement("td");
            const editButton = document.createElement("button");

            editButton.type = "button";
            editButton.textContent = "Update";
            editButton.className = "action-button";

            editButton.addEventListener("click", () => {
                updateLibraryRecord(record);
            });

            actionCell.appendChild(editButton);
            row.appendChild(actionCell);

            tableBody.appendChild(row);
        });
    }

    async function updateLibraryRecord(record) {
        const booksInput = prompt(
            "Enter the number of unreturned books:",
            record.unreturned_books
        );

        if (booksInput === null) {
            return;
        }

        const books = Number(booksInput);

        if (
            !Number.isInteger(books) ||
            books < 0
        ) {
            alert("Enter a valid non-negative whole number.");
            return;
        }

        const finesInput = prompt(
            "Enter the unpaid fines amount:",
            record.unpaid_fines
        );

        if (finesInput === null) {
            return;
        }

        const fines = Number(finesInput);

        if (
            finesInput.trim() === "" ||
            !Number.isFinite(fines) ||
            fines < 0
        ) {
            alert("Enter a valid non-negative fines amount.");
            return;
        }

        if (!confirm("Save the Library record changes?")) {
            return;
        }

        try {
            const csrfResult = await apiRequest("/api/csrf-token");

            const result = await apiRequest(
                `/api/library/records/${record.id}`,
                {
                    method: "PATCH",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": csrfResult.csrf_token
                    },
                    body: JSON.stringify({
                        unreturned_books: books,
                        unpaid_fines: fines
                    })
                }
            );

            alert(result.message);

            await loadLibraryRecords();

        } catch (error) {
            alert(error.message);
        }
    }

    searchInput.addEventListener("input", () => {
        const searchValue = searchInput.value
            .trim()
            .toLowerCase();

        const filteredRecords = libraryRecords.filter(record => {
            const studentName =
                `${record.first_name} ${record.last_name}`.toLowerCase();

            return (
                record.student_no.toLowerCase().includes(searchValue) ||
                studentName.includes(searchValue)
            );
        });

        renderTable(filteredRecords);
    });

    loadLibraryRecords();
});
