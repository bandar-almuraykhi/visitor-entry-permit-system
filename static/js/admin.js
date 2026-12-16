// Get Dashboard Elements
const permitsTableBody = document.getElementById("permitsTableBody");
const permitCount = document.getElementById("permitCount");
const searchInput = document.getElementById("searchInput");
const statusFilter = document.getElementById("statusFilter");


// Retrieve All Permits
async function loadPermits() {

    try {

        // Build Search and Filter Parameters
        const params = new URLSearchParams();

        if (searchInput.value.trim()) {
            params.set("search", searchInput.value.trim());
        }

        if (statusFilter.value) {
            params.set("status", statusFilter.value);
        }

        // Retrieve Permits from the API
        const data = await apiRequest(
            `/api/admin/permits?${params.toString()}`
        );

        // Display Permit Count
        permitCount.textContent = `Total Permits: ${data.count}`;

        // Display Permits
        renderPermits(data.permits);

    } catch (error) {

        showMessage(error.message, "error");
    }
}


// Display Permits in the Table
function renderPermits(permits) {

    permitsTableBody.textContent = "";

    // Handle Empty Results
    if (permits.length === 0) {

        const row = permitsTableBody.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 12;
        cell.textContent = "No permits found.";

        return;
    }

    permits.forEach(function (permit) {

        const row = permitsTableBody.insertRow();

        // Permit Information
        const values = [
            permit.id,
            permit.full_name,
            permit.visitor_email,
            permit.national_id,
            permit.phone,
            permit.company,
            permit.purpose,
            permit.valid_from,
            permit.valid_to
        ];

        values.forEach(function (value) {

            const cell = row.insertCell();
            cell.textContent = value;
        });

        // Permit Status
        const statusCell = row.insertCell();

        const statusBadge = document.createElement("span");

        statusBadge.textContent = permit.status;
        statusBadge.className =
            `status-badge status-${permit.status.toLowerCase()}`;

        statusCell.appendChild(statusBadge);

        // Permit Code
        const codeCell = row.insertCell();

        codeCell.textContent = permit.permit_code || "-";
// Permit Actions
const actionsCell = row.insertCell();

// Display Actions for Pending Permits
if (permit.status === "PENDING") {

    // Create Approve Button
    const approveBtn = document.createElement("button");

    approveBtn.type = "button";
    approveBtn.textContent = "Approve";
    approveBtn.className = "btn btn-success";

    approveBtn.addEventListener("click", function () {

        approvePermit(permit.id);
    });

    actionsCell.appendChild(approveBtn);

    // Create Reject Button
    const rejectBtn = document.createElement("button");

    rejectBtn.type = "button";
    rejectBtn.textContent = "Reject";
    rejectBtn.className = "btn btn-danger";

    rejectBtn.addEventListener("click", function () {

        rejectPermit(permit.id);
    });

    actionsCell.appendChild(rejectBtn);

} else if (permit.status === "APPROVED" || permit.status === "USED") {

    // Create View Permit Link
    const viewLink = document.createElement("a");

    viewLink.href = `/permit/${permit.id}`;
    viewLink.textContent = "View Permit";
    viewLink.className = "btn btn-primary";

    actionsCell.appendChild(viewLink);

} else {

    actionsCell.textContent = "-";
}
    });
}


// Load Permits When the Page Opens
loadPermits();


// Handle Search Button
document.getElementById("searchBtn").addEventListener("click", function () {

    clearMessage();
    loadPermits();
});


// Handle Status Filter
statusFilter.addEventListener("change", function () {

    clearMessage();
    loadPermits();
});


// Handle Search Using Enter Key
searchInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter") {

        event.preventDefault();
        clearMessage();
        loadPermits();
    }
});


// Reset Search and Status Filters
document.getElementById("resetFilterBtn").addEventListener("click", function () {

    searchInput.value = "";
    statusFilter.value = "";

    clearMessage();
    loadPermits();
});

// Approve a Pending Permit
async function approvePermit(permitId) {

    clearMessage();

    // Confirm Approval
    const confirmed = window.confirm(
        "Are you sure you want to approve this permit?"
    );

    if (!confirmed) {
        return;
    }

    try {

        // Send Approval Request
        const result = await apiRequest(
            `/api/admin/permits/${permitId}/approve`,
            "POST"
        );

        // Display Success Message and Generated Code
        showMessage(
            `${result.message} Permit Code: ${result.permit_code}`,
            "success"
        );

        // Refresh Permit List
        await loadPermits();

        // Refresh Reports
        await loadReports();

    } catch (error) {

        showMessage(error.message, "error");
    }
}


// Reject a Pending Permit
async function rejectPermit(permitId) {

    clearMessage();

    // Request Rejection Reason
    const reason = window.prompt(
        "Please enter the rejection reason:"
    );

    // Handle Cancelled Prompt
    if (reason === null) {
        return;
    }

    // Validate Rejection Reason
    if (!reason.trim()) {

        showMessage("Rejection reason is required.", "error");
        return;
    }

        // Validate Rejection Reason Length
    if (reason.trim().length > 5000) {

        showMessage("Rejection reason is too long.", "error");
        return;
    }

    try {

        // Send Rejection Request
        const result = await apiRequest(
            `/api/admin/permits/${permitId}/reject`,
            "POST",
            {
                rejection_reason: reason.trim()
            }
        );

        // Display Success Message
        showMessage(result.message, "success");

        // Refresh Permit List
        await loadPermits();

        // Refresh Reports
        await loadReports();

    } catch (error) {

        showMessage(error.message, "error");
    }
}

// Update Permit Statistics Cards
function updateStatistics(report) {

    // Initialize Total Permits
    let totalPermits = 0;

    // Map Permit Statuses to Statistics Elements
    const statusElements = {
        PENDING: "pendingStat",
        APPROVED: "approvedStat",
        REJECTED: "rejectedStat",
        USED: "usedStat",
        EXPIRED: "expiredStat"
    };

    // Update Each Status Count
    report.forEach(function (item) {

        totalPermits += Number(item.total);

        const elementId = statusElements[item.status];

        if (elementId) {
            document.getElementById(elementId).textContent = item.total;
        }
    });

    // Update Total Permits
    document.getElementById("totalStat").textContent = totalPermits;
}

// Retrieve Admin Reports
async function loadReports() {

    try {

        // Retrieve Permits by Status
        const statusData = await apiRequest("/api/reports/status");

        // Update Statistics Cards
updateStatistics(statusData.report);

        renderReport(
            "statusReportBody",
            statusData.report,
            ["status", "total"]
        );

        // Retrieve Visitors per Day
        const dailyData = await apiRequest("/api/reports/daily");

        renderReport(
            "dailyReportBody",
            dailyData.report,
            ["visit_date", "total_visitors"]
        );

        // Retrieve Visitors per Company
        const companyData = await apiRequest("/api/reports/company");

        renderReport(
            "companyReportBody",
            companyData.report,
            ["company", "total_visitors"]
        );

    } catch (error) {

        showMessage(error.message, "error");
    }
}


// Display Report Data in a Table
function renderReport(tableId, report, columns) {

    const tableBody = document.getElementById(tableId);

    tableBody.textContent = "";

    // Handle Empty Reports
    if (report.length === 0) {

        const row = tableBody.insertRow();
        const cell = row.insertCell();

        cell.colSpan = columns.length;
        cell.textContent = "No data available.";

        return;
    }

    // Display Report Rows
    report.forEach(function (item) {

        const row = tableBody.insertRow();

        columns.forEach(function (column) {

            const cell = row.insertCell();

            cell.textContent = item[column];
        });
    });
}


// Load Reports When the Page Opens
loadReports();

// Get CSV Export Elements
const exportsTableBody = document.getElementById("exportsTableBody");
const exportCount = document.getElementById("exportCount");


// Retrieve Previously Exported Files
async function loadExports() {

    try {

        // Retrieve Exported Files from the API
        const data = await apiRequest("/api/reports/exports");

        // Display Export Count
        exportCount.textContent = `Total Exported Files: ${data.count}`;

        // Display Exported Files
        renderExports(data.files);

    } catch (error) {

        showMessage(error.message, "error");
    }
}


// Display Exported Files in the Table
function renderExports(files) {

    exportsTableBody.textContent = "";

    // Handle Empty Results
    if (files.length === 0) {

        const row = exportsTableBody.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 3;
        cell.textContent = "No exported files available.";

        return;
    }

    // Display Exported File Information
    files.forEach(function (file) {

        const row = exportsTableBody.insertRow();

        // File Name
        const nameCell = row.insertCell();
        nameCell.textContent = file.filename;

        // Export Date
        const dateCell = row.insertCell();
        dateCell.textContent = file.created_at;

        // Download Link
        const downloadCell = row.insertCell();

        const downloadLink = document.createElement("a");

        downloadLink.href = file.download_url;
        downloadLink.textContent = "Download";
        downloadLink.className = "btn btn-primary";

        downloadCell.appendChild(downloadLink);
    });
}


// Load Exported Files When the Page Opens
loadExports();

// Export a Report as CSV
async function exportReport(reportType) {

    clearMessage();

    try {

        // Send CSV Export Request
        const result = await apiRequest(
            "/api/reports/export",
            "POST",
            {
                report_type: reportType
            }
        );

        // Display Success Message
        showMessage(
            `${result.message} File: ${result.filename}`,
            "success"
        );

        // Refresh Exported Files
        await loadExports();

    } catch (error) {

        showMessage(error.message, "error");
    }
}


// Handle Export CSV Buttons
document.querySelectorAll(".export-btn").forEach(function (button) {

    button.addEventListener("click", async function () {

        // Get the Selected Report Type
        const reportType = button.dataset.reportType;

        // Prevent Repeated Clicks During Export
        button.disabled = true;

        try {

            await exportReport(reportType);

        } finally {

            button.disabled = false;
        }
    });
});