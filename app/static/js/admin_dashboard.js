
document.addEventListener("DOMContentLoaded", () => {
    const totalStudents = document.getElementById("totalStudents");
    const clearedCount = document.getElementById("clearedCount");
    const holdCount = document.getElementById("holdCount");
    const pendingCount = document.getElementById("pendingCount");
    const notApplicableCount = document.getElementById("notApplicableCount");

    const searchInput = document.getElementById("studentSearch");
    const clearSearchButton = document.getElementById("clearSearch");
    const tableBody = document.getElementById("studentTableBody");
    const recordCount = document.getElementById("recordCount");
    const dashboardError = document.getElementById("dashboardError");

    let studentRecords = [];

    async function fetchAPI(url) {
        const response = await fetch(url, {
            method: "GET",
            credentials: "same-origin",
            headers: {
                "Accept": "application/json"
            }
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || `Request failed: ${response.status}`);
        }

        return data;
    }

    function updateSummary(records) {
        totalStudents.textContent = records.length;

        const summary = {
            CLEARED: 0,
            HOLD: 0,
            PENDING: 0,
            NOT_APPLICABLE: 0
        };

        records.forEach(record => {
            const status = record.overall_status;

            if (Object.prototype.hasOwnProperty.call(summary, status)) {
                summary[status]++;
            }
        });

        clearedCount.textContent = summary.CLEARED;
        holdCount.textContent = summary.HOLD;
        pendingCount.textContent = summary.PENDING;
        notApplicableCount.textContent = summary.NOT_APPLICABLE;
    }

    function createStatusBadge(status) {
        const badge = document.createElement("span");

        badge.className = `status ${status}`;
        badge.textContent = status || "UNKNOWN";

        return badge;
    }

    function renderTable(records) {
        tableBody.replaceChildren();

        if (records.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 7;
            cell.textContent = "No student records found.";

            row.appendChild(cell);
            tableBody.appendChild(row);
        } else {
            records.forEach(record => {
                const row = document.createElement("tr");

                const studentNoCell = document.createElement("td");
                studentNoCell.textContent = record.student_no;

                const nameCell = document.createElement("td");
                const nameLink = document.createElement("a");

                nameLink.href = `/student/${encodeURIComponent(record.student_no)}`;
                nameLink.textContent = `${record.first_name} ${record.last_name}`;
                nameLink.style.color = "#176B45";
                nameLink.style.textDecoration = "none";
                nameLink.style.fontWeight = "bold";

                nameCell.appendChild(nameLink);

                const programCell = document.createElement("td");
                programCell.textContent = record.program || "";

                const yearCell = document.createElement("td");
                yearCell.textContent = record.year_level ?? "";

                const libraryCell = document.createElement("td");
                libraryCell.appendChild(createStatusBadge(record.library_status));

                const accountingCell = document.createElement("td");
                accountingCell.appendChild(createStatusBadge(record.accounting_status));

                const overallCell = document.createElement("td");
                overallCell.appendChild(createStatusBadge(record.overall_status));

                row.append(
                    studentNoCell,
                    nameCell,
                    programCell,
                    yearCell,
                    libraryCell,
                    accountingCell,
                    overallCell
                );

                tableBody.appendChild(row);
            });
        }

        recordCount.textContent = `Showing ${records.length} student record(s).`;
    }

    function filterRecords() {
        const searchValue = searchInput.value.trim().toLowerCase();

        const filteredRecords = studentRecords.filter(record => {
            const studentName = `${record.first_name} ${record.last_name}`.toLowerCase();

            return (
                record.student_no.toLowerCase().includes(searchValue) ||
                studentName.includes(searchValue) ||
                (record.program || "").toLowerCase().includes(searchValue)
            );
        });

        renderTable(filteredRecords);
    }

    async function loadDashboard() {
        try {
            dashboardError.textContent = "";
            recordCount.textContent = "Loading student records...";

            const [studentsResponse, clearanceResponse] = await Promise.all([
                fetchAPI("/api/students"),
                fetchAPI("/api/clearance")
            ]);

            const clearanceByStudent = new Map(
                clearanceResponse.data.map(record => [
                    record.student_no,
                    record
                ])
            );

            studentRecords = studentsResponse.data.map(student => {
                const clearance = clearanceByStudent.get(student.student_no);

                return {
                    ...student,
                    library_status: clearance?.library_status || "PENDING",
                    accounting_status: clearance?.accounting_status || "PENDING",
                    overall_status: clearance?.overall_status || "PENDING"
                };
            });

            updateSummary(studentRecords);
            renderTable(studentRecords);

        } catch (error) {
            console.error("Dashboard loading error:", error);

            dashboardError.textContent =
                `Unable to load dashboard data: ${error.message}`;

            recordCount.textContent = "Unable to retrieve student records.";

            tableBody.replaceChildren();

            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 7;
            cell.textContent = "Dashboard data could not be loaded.";

            row.appendChild(cell);
            tableBody.appendChild(row);
        }
    }

    searchInput.addEventListener("input", filterRecords);

    clearSearchButton.addEventListener("click", () => {
        searchInput.value = "";
        filterRecords();
    });

    loadDashboard();
});
