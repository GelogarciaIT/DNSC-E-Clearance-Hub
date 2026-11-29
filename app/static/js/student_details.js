
document.addEventListener("DOMContentLoaded", () => {
    const container = document.getElementById("studentDetails");
    const studentNo = container.dataset.studentNo;

    const loadingMessage = document.getElementById("loadingMessage");
    const errorMessage = document.getElementById("errorMessage");

    function setStatus(elementId, status) {
        const element = document.getElementById(elementId);
        const safeStatus = status || "UNKNOWN";

        element.className = "status " + safeStatus;
        element.textContent = safeStatus;
    }

    function displayReasons(elementId, reasons) {
        const container = document.getElementById(elementId);
        container.replaceChildren();

        if (!Array.isArray(reasons) || reasons.length === 0) {
            const item = document.createElement("li");
            item.textContent = "No clearance reasons recorded.";
            container.appendChild(item);
            return;
        }

        reasons.forEach(reason => {
            const item = document.createElement("li");
            item.textContent = reason;
            container.appendChild(item);
        });
    }

    function displayOverallReasons(reasons) {
        const container = document.getElementById("overallReasons");
        container.replaceChildren();

        if (!Array.isArray(reasons) || reasons.length === 0) {
            const paragraph = document.createElement("p");
            paragraph.textContent = "No outstanding clearance reasons.";
            container.appendChild(paragraph);
            return;
        }

        reasons.forEach(reason => {
            const paragraph = document.createElement("p");
            paragraph.textContent = reason;
            container.appendChild(paragraph);
        });
    }

    async function loadStudentDetails() {
        try {
            const response = await fetch(
                `/api/clearance/${encodeURIComponent(studentNo)}`,
                {
                    method: "GET",
                    credentials: "same-origin",
                    headers: {
                        "Accept": "application/json"
                    }
                }
            );

            const student = await response.json();

            if (!response.ok) {
                throw new Error(
                    student.error || `Request failed: ${response.status}`
                );
            }

            document.getElementById("studentName").textContent =
                student.name || "Student";

            document.getElementById("studentNumber").textContent =
                student.student_no || studentNo;

            document.getElementById("academicTerm").textContent =
                student.term || "Not available";

            setStatus("overallStatus", student.overall_status);
            setStatus("libraryStatus", student.library_status);
            setStatus("accountingStatus", student.accounting_status);
            setStatus("studentAffairsStatus", student.student_affairs_status);
            setStatus("overallStatusDetails", student.overall_status);

            displayReasons("libraryReasons", student.library_reasons);
            displayReasons("accountingReasons", student.accounting_reasons);
            displayReasons("studentAffairsReasons", student.student_affairs_reasons);
            displayOverallReasons(student.overall_reasons);

            loadingMessage.textContent = "";

        } catch (error) {
            console.error("Student details loading error:", error);

            loadingMessage.textContent = "";
            errorMessage.textContent =
                `Unable to load student clearance details: ${error.message}`;
        }
    }

    loadStudentDetails();
});
