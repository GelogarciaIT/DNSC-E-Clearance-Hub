
document.addEventListener("DOMContentLoaded", () => {
    const message = document.getElementById("verificationMessage");
    const resultSection = document.getElementById("verificationResult");

    const studentName = document.getElementById("studentName");
    const studentNumber = document.getElementById("studentNumber");
    const academicTerm = document.getElementById("academicTerm");

    const libraryStatus = document.getElementById("libraryStatus");
    const accountingStatus = document.getElementById("accountingStatus");
    const studentAffairsStatus = document.getElementById("studentAffairsStatus");
    const overallStatus = document.getElementById("overallStatus");

    function showMessage(text, type = "") {
        message.textContent = text;
        message.className = "status-message";

        if (type) {
            message.classList.add(type);
        }
    }

    function displayResult(data) {
        studentName.textContent = data.student_name || "—";
        studentNumber.textContent = data.student_no || "—";
        academicTerm.textContent = data.term || "—";

        libraryStatus.textContent = data.library_status || "—";
        accountingStatus.textContent = data.accounting_status || "—";
        studentAffairsStatus.textContent =
            data.student_affairs_status || "—";

        overallStatus.textContent = data.overall_status || "—";

        resultSection.style.display = "block";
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

    async function verifyToken(token) {
        showMessage("Verifying QR code. Please wait...");

        const csrfToken = await getCsrfToken();

        const response = await fetch("/api/clearance/qr/verify", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-CSRFToken": csrfToken
            },
            body: JSON.stringify({
                token: token
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.error || "QR verification failed."
            );
        }

        if (data.valid !== true) {
            throw new Error(
                data.error || "The QR code is not valid."
            );
        }

        displayResult(data);

        showMessage(
            "QR code verified successfully. The student's current clearance is valid.",
            "success"
        );
    }

    // Read the token from the QR URL fragment.
    const token = window.location.hash.substring(1);

    // Remove the token from the address bar and browser history.
    if (window.location.hash) {
        window.history.replaceState(
            null,
            "",
            window.location.pathname + window.location.search
        );
    }

    if (!token || !token.trim()) {
        showMessage(
            "No QR verification token was found. Please scan an official clearance QR code.",
            "warning"
        );
        return;
    }

    verifyToken(token.trim()).catch((error) => {
        console.error("QR verification error:", error);

        showMessage(
            error.message || "Unable to verify this QR code.",
            "error"
        );
    });
});
