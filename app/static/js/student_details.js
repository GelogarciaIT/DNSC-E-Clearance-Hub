
document.addEventListener("DOMContentLoaded", () => {
    const container = document.getElementById("studentDetails");
    const studentNo = container.dataset.studentNo;

    const loadingMessage = document.getElementById("loadingMessage");
    const errorMessage = document.getElementById("errorMessage");

    // QR elements
    const generateQrButton = document.getElementById("generateQrButton");
    const qrEligibilityMessage = document.getElementById("qrEligibilityMessage");
    const qrMessage = document.getElementById("qrMessage");
    const qrResult = document.getElementById("qrResult");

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

    function updateQrEligibility(overallStatus) {
        if (overallStatus === "CLEARED") {
            generateQrButton.style.display = "inline-block";

            qrEligibilityMessage.textContent =
                "Your clearance is fully CLEARED. You may now generate your official digital clearance QR code.";
        } else {
            generateQrButton.style.display = "none";
            qrResult.style.display = "none";

            qrEligibilityMessage.textContent =
                "Your QR code is unavailable because your overall clearance is not yet fully CLEARED.";
        }
    }

    function formatDate(value) {
        const date = new Date(value);

        if (Number.isNaN(date.getTime())) {
            return value || "Not available";
        }

        return date.toLocaleString();
    }

    async function getCsrfToken() {
        const response = await fetch("/api/csrf-token", {
            method: "GET",
            credentials: "same-origin",
            headers: {
                "Accept": "application/json"
            }
        });

        const data = await response.json();

        if (!response.ok || !data.csrf_token) {
            throw new Error("Unable to obtain security token.");
        }

        return data.csrf_token;
    }

    async function generateQrCode() {
        generateQrButton.disabled = true;
        generateQrButton.textContent = "Generating...";
        qrMessage.textContent = "";
        qrResult.style.display = "none";

        try {
            const csrfToken = await getCsrfToken();

            const response = await fetch(
                `/api/clearance/${encodeURIComponent(studentNo)}/qr`,
                {
                    method: "POST",
                    credentials: "same-origin",
                    headers: {
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                        "X-CSRFToken": csrfToken
                    }
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.error || "Unable to generate your QR code."
                );
            }

            document.getElementById("qrImage").src = data.qr_image;

            document.getElementById("qrIssuedAt").textContent =
                formatDate(data.issued_at);

            document.getElementById("qrExpiresAt").textContent =
                formatDate(data.expires_at);

            qrResult.style.display = "block";

            qrMessage.textContent =
                "Your digital clearance QR code was generated successfully.";

        } catch (error) {
            console.error("QR generation error:", error);

            qrMessage.textContent = error.message;
        } finally {
            generateQrButton.disabled = false;
            generateQrButton.textContent = "Generate New QR Code";
        }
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

            updateQrEligibility(student.overall_status);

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

    generateQrButton.addEventListener("click", generateQrCode);

    loadStudentDetails();
});
