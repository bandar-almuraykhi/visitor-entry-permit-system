// Get Dashboard Elements
const permitsTableBody = document.getElementById("permitsTableBody");
const permitCount = document.getElementById("permitCount");
const searchInput = document.getElementById("searchInput");
const statusFilter = document.getElementById("statusFilter");


// Retrieve Visitor Permits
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

        // Send GET Request
        const data = await apiRequest(
            `/api/permits?${params.toString()}`
        );

        // Display Permit Count
        permitCount.textContent = `Total Permits: ${data.count}`;

        // Display Permit Records
        renderPermits(data.permits);

    } catch (error) {

        showMessage(error.message, "error");
    }
}


// Display Permits in the Table
function renderPermits(permits) {

    // Clear Previous Records
    permitsTableBody.textContent = "";

    // Handle Empty Results
    if (permits.length === 0) {

        const row = permitsTableBody.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 9;
        cell.textContent = "No permits found.";

        return;
    }

    // Create a Row for Each Permit
    permits.forEach(function (permit) {

        const row = permitsTableBody.insertRow();

        // Permit Information
        const values = [
            permit.id,
            permit.full_name,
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

        // Display Rejection Reason
const rejectionCell = row.insertCell();
rejectionCell.textContent = permit.rejection_reason || "-";

// Permit Actions
const actionsCell = row.insertCell();

// Display Edit Button for Pending Permits
if (permit.status === "PENDING") {

    const editBtn = document.createElement("button");

    editBtn.type = "button";
    editBtn.textContent = "Edit";
    editBtn.className = "btn btn-secondary";

    editBtn.addEventListener("click", function () {

        editPermit(permit.id);
    });

    actionsCell.appendChild(editBtn);
    // Create Cancel Permit Button
const cancelBtn = document.createElement("button");

cancelBtn.type = "button";
cancelBtn.textContent = "Cancel";
cancelBtn.className = "btn btn-danger";

cancelBtn.addEventListener("click", function () {

    cancelPermit(permit.id);
});

actionsCell.appendChild(cancelBtn);

} else if (permit.status === "APPROVED" || permit.status === "USED") {

    // Create View Permit Link
    const viewLink = document.createElement("a");

    viewLink.textContent = "View Permit";
    viewLink.href = `/permit/${permit.id}`;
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

// Get Permit Form
const permitForm = document.getElementById("permitForm");


// Convert Date to API Format
function formatDateForAPI(value) {

    return value.replace("T", " ") + ":00";
}


// Handle Permit Form Submission
permitForm.addEventListener("submit", async function (event) {

    event.preventDefault();
    clearMessage();

    // Get Permit Data
    const data = {
        full_name: document.getElementById("fullName").value.trim(),
        national_id: document.getElementById("nationalId").value.trim(),
        phone: document.getElementById("phone").value.trim(),
        company: document.getElementById("company").value.trim(),
        purpose: document.getElementById("purpose").value.trim(),
        valid_from: document.getElementById("validFrom").value,
        valid_to: document.getElementById("validTo").value
    };

    // Validate Required Fields
    if (Object.values(data).some(value => !value)) {

        showMessage("All fields are required.", "error");
        return;
    }

    // Get Current Time Rounded Down to the Minute
    const currentTime = new Date();
    const currentMinute = new Date(currentTime);
    currentMinute.setSeconds(0, 0);

    // Validate Start Date
    if (new Date(data.valid_from) < currentMinute) {

        showMessage("Start date cannot be in the past.", "error");
        return;
    }

    // Validate End Date
    if (new Date(data.valid_to) <= new Date(data.valid_from)) {

        showMessage("End date must be after start date.", "error");
        return;
    }

    // Ensure the End Date Is in the Future
    if (new Date(data.valid_to) <= currentTime) {

        showMessage("End date must be in the future.", "error");
        return;
    }

    // Format Dates for the API
    data.valid_from = formatDateForAPI(data.valid_from);
    data.valid_to = formatDateForAPI(data.valid_to);

    try {

// Get Permit ID
const permitId = document.getElementById("permitId").value;

// Determine Request URL and Method
const url = permitId
    ? `/api/permits/${permitId}`
    : "/api/permits";

const method = permitId ? "PUT" : "POST";

// Send Create or Update Request
const result = await apiRequest(url, method, data);

        // Display Success Message
        showMessage(result.message, "success");

// Reset Form
resetPermitForm();

        // Refresh Permit List
        await loadPermits();

    } catch (error) {

        showMessage(error.message, "error");
    }
});

// Load Permit Data into the Edit Form
async function editPermit(permitId) {

    clearMessage();

    try {

        // Retrieve Permit Details
        const data = await apiRequest(`/api/permits/${permitId}`);

        const permit = data.permit;

        // Validate Permit Status
        if (permit.status !== "PENDING") {

            showMessage("Only pending permits can be updated.", "error");
            return;
        }

        // Populate Form Fields
        document.getElementById("permitId").value = permit.id;
        document.getElementById("fullName").value = permit.full_name;
        document.getElementById("nationalId").value = permit.national_id;
        document.getElementById("phone").value = permit.phone;
        document.getElementById("company").value = permit.company;
        document.getElementById("purpose").value = permit.purpose;

        // Convert Dates to Input Format
        document.getElementById("validFrom").value =
            permit.valid_from.replace(" ", "T").slice(0, 16);

        document.getElementById("validTo").value =
            permit.valid_to.replace(" ", "T").slice(0, 16);

        // Switch Form to Edit Mode
        document.getElementById("formTitle").textContent = "Edit Permit";
        document.getElementById("submitBtn").textContent = "Update Permit";
        document.getElementById("cancelEditBtn").hidden = false;

        // Scroll to Permit Form
        permitForm.scrollIntoView({ behavior: "smooth" });

    } catch (error) {

        showMessage(error.message, "error");
    }
}

// Reset Permit Form to Create Mode
function resetPermitForm() {

    permitForm.reset();

    document.getElementById("permitId").value = "";
    document.getElementById("formTitle").textContent = "Create New Permit";
    document.getElementById("submitBtn").textContent = "Create Permit";
    document.getElementById("cancelEditBtn").hidden = true;
}


// Handle Cancel Editing Button
document.getElementById("cancelEditBtn").addEventListener("click", function () {

    clearMessage();
    resetPermitForm();
});

// Cancel a Pending Permit
async function cancelPermit(permitId) {

    clearMessage();

    // Confirm Permit Cancellation
    const confirmed = window.confirm(
        "Are you sure you want to cancel this permit?"
    );

    if (!confirmed) {
        return;
    }

    try {

        // Send Delete Request
        const result = await apiRequest(
            `/api/permits/${permitId}`,
            "DELETE"
        );

        // Display Success Message
        showMessage(result.message, "success");

        // Reset Form if the Cancelled Permit Is Being Edited
        if (document.getElementById("permitId").value === String(permitId)) {

            resetPermitForm();
        }

        // Refresh Permit List
        await loadPermits();

    } catch (error) {

        showMessage(error.message, "error");
    }
}