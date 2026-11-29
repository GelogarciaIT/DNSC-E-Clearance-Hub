
document.addEventListener("DOMContentLoaded", () => {
    const recordsBody = document.getElementById("studentRecordsBody");
    const obligationsBody = document.getElementById("obligationsBody");

    const addForm = document.getElementById("addObligationForm");
    const messageBox = document.getElementById("apiMessage");

    let csrfToken = "";

    async function getCsrfToken() {
        const response = await fetch("/api/csrf-token", {
            credentials: "same-origin",
            headers: { "Accept": "application/json" }
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to obtain CSRF token.");
        }

        csrfToken = data.csrf_token;
    }

    async function apiRequest(url, options = {}) {
        const method = options.method || "GET";

        const headers = {
            "Accept": "application/json",
            ...options.headers
        };

        if (method !== "GET") {
            if (!csrfToken) {
                await getCsrfToken();
            }

            headers["Content-Type"] = "application/json";
            headers["X-CSRFToken"] = csrfToken;
        }

        const response = await fetch(url, {
            ...options,
            method,
            headers,
            credentials: "same-origin"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || `Request failed: ${response.status}`);
        }

        return data;
    }

    function showMessage(message, isError = false) {
        messageBox.textContent = message;
        messageBox.style.display = "block";
        messageBox.style.background = isError ? "#ffe0e0" : "#e8f5e9";
        messageBox.style.color = isError ? "#b42318" : "#187443";
    }

    function createCell(value) {
        const cell = document.createElement("td");
        cell.textContent = value ?? "";
        return cell;
    }

    function createButton(label, action, recordId = "", studentNo = "") {
        const button = document.createElement("button");

        button.type = "button";
        button.textContent = label;
        button.className = "success";
        button.dataset.action = action;

        if (recordId) {
            button.dataset.recordId = recordId;
        }

        if (studentNo) {
            button.dataset.studentNo = studentNo;
        }

        return button;
    }

    async function loadStudentRecords() {
        const response = await apiRequest("/api/student-affairs/records");

        recordsBody.replaceChildren();

        if (!response.data.length) {
            const row = document.createElement("tr");
            const cell = createCell("No student records found.");
            cell.colSpan = 7;
            cell.className = "empty";
            row.appendChild(cell);
            recordsBody.appendChild(row);
            return;
        }

        response.data.forEach(record => {
            const row = document.createElement("tr");

            row.append(
                createCell(record.student_no),
                createCell(`${record.first_name} ${record.last_name}`),
                createCell(record.program),
                createCell(record.year_level),
                createCell(record.status),
                createCell(record.outstanding_count)
            );

            const actionCell = document.createElement("td");

            if (
                record.status === "ENROLLED" &&
                Number(record.outstanding_count) === 0
            ) {
                actionCell.appendChild(
                    createButton(
                        "Review Clearance",
                        "review",
                        "",
                        record.student_no
                    )
                );
            } else {
                actionCell.textContent = "Not eligible";
            }

            row.appendChild(actionCell);
            recordsBody.appendChild(row);
        });
    }

    async function loadObligations() {
        const response = await apiRequest("/api/student-affairs/obligations");

        obligationsBody.replaceChildren();

        if (!response.data.length) {
            const row = document.createElement("tr");
            const cell = createCell("No Student Affairs obligations recorded.");
            cell.colSpan = 7;
            cell.className = "empty";
            row.appendChild(cell);
            obligationsBody.appendChild(row);
            return;
        }

        response.data.forEach(item => {
            const row = document.createElement("tr");

            row.append(
                createCell(item.id),
                createCell(item.student_no),
                createCell(`${item.first_name} ${item.last_name}`),
                createCell(item.obligation_type),
                createCell(item.description),
                createCell(item.status)
            );

            const actionCell = document.createElement("td");

            if (item.status === "OUTSTANDING") {
                actionCell.appendChild(
                    createButton("Mark Cleared", "clear", item.id)
                );
            } else {
                actionCell.textContent = "Cleared";
            }

            row.appendChild(actionCell);
            obligationsBody.appendChild(row);
        });
    }

    async function loadDashboard() {
        try {
            await Promise.all([
                loadStudentRecords(),
                loadObligations()
            ]);
        } catch (error) {
            console.error("Student Affairs loading error:", error);
            showMessage(error.message, true);
        }
    }

    addForm.addEventListener("submit", async event => {
        event.preventDefault();

        const formData = new FormData(addForm);

        const payload = {
            student_no: formData.get("student_no").trim(),
            obligation_type: formData.get("obligation_type"),
            description: formData.get("description").trim()
        };

        try {
            const result = await apiRequest(
                "/api/student-affairs/obligations",
                {
                    method: "POST",
                    body: JSON.stringify(payload)
                }
            );

            addForm.reset();
            showMessage(result.message);

            await loadDashboard();

        } catch (error) {
            showMessage(error.message, true);
        }
    });

    document.addEventListener("click", async event => {
        const button = event.target.closest("button[data-action]");

        if (!button) {
            return;
        }

        const action = button.dataset.action;
        button.disabled = true;

        try {
            if (action === "clear") {
                const recordId = button.dataset.recordId;

                const result = await apiRequest(
                    `/api/student-affairs/obligations/${recordId}`,
                    {
                        method: "PATCH",
                        body: JSON.stringify({
                            status: "CLEARED"
                        })
                    }
                );

                showMessage(result.message);

            } else if (action === "review") {
                const studentNo = button.dataset.studentNo;

                const result = await apiRequest(
                    `/api/student-affairs/review/${encodeURIComponent(studentNo)}`,
                    {
                        method: "POST",
                        body: JSON.stringify({
                            term: document.getElementById("academicTerm").textContent.trim()
                        })
                    }
                );

                showMessage(result.message);
            }

            await loadDashboard();

        } catch (error) {
            showMessage(error.message, true);
        } finally {
            button.disabled = false;
        }
    });

    loadDashboard();
});
