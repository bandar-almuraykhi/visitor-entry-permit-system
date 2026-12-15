// Get Dashboard Elements
const verifyForm = document.getElementById("verifyForm");
const permitCode = document.getElementById("permitCode");
const permitDetails = document.getElementById("permitDetails");
const entryBtn = document.getElementById("entryBtn");
const exitBtn = document.getElementById("exitBtn");


// Display Permit Details
function displayPermitDetails(permit) {

    document.getElementById("detailId").textContent = permit.id;
    document.getElementById("detailName").textContent = permit.full_name;
    document.getElementById("detailNationalId").textContent = permit.national_id;
    document.getElementById("detailPhone").textContent = permit.phone;
    document.getElementById("detailCompany").textContent = permit.company;
    document.getElementById("detailPurpose").textContent = permit.purpose;
    document.getElementById("detailValidFrom").textContent = permit.valid_from;
    document.getElementById("detailValidTo").textContent = permit.valid_to;
    document.getElementById("detailStatus").textContent = permit.status;
    document.getElementById("detailCode").textContent = permit.permit_code;

    permitDetails.hidden = false;
}


// Verify Permit Code
async function verifyPermit() {

    clearMessage();

    // Hide Previous Permit Details
    permitDetails.hidden = true;

    // Get Permit Code
    const code = permitCode.value.trim();

    // Validate Permit Code
    if (!code) {

        showMessage("Permit code is required.", "error");
        return;
    }

    try {

        // Send Verification Request
        const result = await apiRequest(
            "/api/entrance/verify",
            "POST",
            {
                permit_code: code
            }
        );

        // Display Permit Details
        displayPermitDetails(result.permit);

        // Display Success Message
        showMessage(result.message, "success");

    } catch (error) {

        showMessage(error.message, "error");
    }
}


// Handle Verification Form Submission
verifyForm.addEventListener("submit", function (event) {

    event.preventDefault();

    verifyPermit();
});


// Hide Previous Details When the Code Changes
permitCode.addEventListener("input", function () {

    permitDetails.hidden = true;

    clearMessage();
});


// Handle Clear Button
document.getElementById("clearBtn").addEventListener("click", function () {

    verifyForm.reset();

    permitDetails.hidden = true;

    clearMessage();
});
// Register Visitor Entry
entryBtn.addEventListener("click", async function () {

    clearMessage();

    // Get Permit Code
    const code = permitCode.value.trim();

    // Validate Permit Code
    if (!code) {

        showMessage("Permit code is required.", "error");
        return;
    }

    // Confirm Visitor Entry
    if (!window.confirm("Confirm visitor entry?")) {
        return;
    }

    try {

        // Send Entry Request
        const result = await apiRequest(
            "/api/entrance/entry",
            "POST",
            {
                permit_code: code
            }
        );

        // Update Displayed Permit Status
        document.getElementById("detailStatus").textContent =
            result.status;

        // Display Success Message
        showMessage(result.message, "success");

    } catch (error) {

        showMessage(error.message, "error");
    }
});


// Register Visitor Exit
exitBtn.addEventListener("click", async function () {

    clearMessage();

    // Get Permit Code
    const code = permitCode.value.trim();

    // Validate Permit Code
    if (!code) {

        showMessage("Permit code is required.", "error");
        return;
    }

    // Confirm Visitor Exit
    if (!window.confirm("Confirm visitor exit?")) {
        return;
    }

    try {

        // Send Exit Request
        const result = await apiRequest(
            "/api/entrance/exit",
            "POST",
            {
                permit_code: code
            }
        );

        // Display Success Message
        showMessage(result.message, "success");

        // Hide Previous Permit Details
        permitDetails.hidden = true;

    } catch (error) {

        showMessage(error.message, "error");
    }
});