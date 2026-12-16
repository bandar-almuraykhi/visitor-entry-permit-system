// Get Dashboard Elements
const verifyForm = document.getElementById("verifyForm");
const permitCode = document.getElementById("permitCode");
const permitDetails = document.getElementById("permitDetails");
const entryBtn = document.getElementById("entryBtn");
const exitBtn = document.getElementById("exitBtn");

// Control Entry and Exit Buttons
function setAllowedAction(action = null) {

    entryBtn.disabled = action !== "entry";
    exitBtn.disabled = action !== "exit";
}


// Disable Both Buttons Initially
setAllowedAction();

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

    // Hide Previous Permit Details and Disable Actions
    permitDetails.hidden = true;
    setAllowedAction();

    // Get Permit Code
    const code = permitCode.value.trim();

    // Validate Permit Code
    if (!code) {

        showMessage("Permit code is required.", "error");
        return;
    }

        // Validate Permit Code Length
    if (code.length > 50) {

        showMessage("Permit code is too long.", "error");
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

        // Enable the Allowed Action
        setAllowedAction(result.allowed_action);

        // Display Success Message
        showMessage(result.message, "success");

    } catch (error) {

        setAllowedAction();
        showMessage(error.message, "error");
    }
}


// Handle Verification Form Submission
verifyForm.addEventListener("submit", function (event) {

    event.preventDefault();

    verifyPermit();
});


// Reset Permit Details and Actions When the Code Changes
permitCode.addEventListener("input", function () {

    permitDetails.hidden = true;
    setAllowedAction();

    clearMessage();
});


// Handle Clear Button
document.getElementById("clearBtn").addEventListener("click", function () {

    verifyForm.reset();

    permitDetails.hidden = true;
    setAllowedAction();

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

        // Validate Permit Code Length
    if (code.length > 50) {

        showMessage("Permit code is too long.", "error");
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

        // Allow Exit After Successful Entry
        setAllowedAction("exit");

        // Display Success Message
        showMessage(result.message, "success");

    } catch (error) {

        setAllowedAction();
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

        // Validate Permit Code Length
    if (code.length > 50) {

        showMessage("Permit code is too long.", "error");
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

        // Hide Permit Details and Disable Actions
        permitDetails.hidden = true;
        setAllowedAction();

    } catch (error) {

        setAllowedAction();
        showMessage(error.message, "error");
    }
});

// Get QR Code Scanner Elements
const qrFile = document.getElementById("qrFile");

// Handle QR Code Image Upload
qrFile.addEventListener("change", async function () {

    clearMessage();

    // Clear Previous Permit Information and Actions
    permitDetails.hidden = true;
    permitCode.value = "";
    setAllowedAction();

    // Get the Selected Image
    const file = qrFile.files[0];

    if (!file) {
        return;
    }

    // Check if the QR Code Library Is Available
    if (typeof Html5Qrcode === "undefined") {

        showMessage(
            "QR scanner is unavailable. Please enter the permit code manually.",
            "error"
        );

        qrFile.value = "";
        return;
    }

    qrFile.disabled = true;

    try {

        // Initialize QR Code Scanner
        const qrScanner = new Html5Qrcode("qrReader");

        // Read the QR Code from the Uploaded Image
        const decodedText = await qrScanner.scanFile(file, false);

        // Set the Scanned Permit Code
        permitCode.value = decodedText.trim();

        // Automatically Verify the Permit
        await verifyPermit();

    } catch (error) {

        showMessage(
            "Unable to read the QR code. Please upload a valid QR code image.",
            "error"
        );

    } finally {

        // Reset the File Input
        qrFile.value = "";
        qrFile.disabled = false;
    }
});