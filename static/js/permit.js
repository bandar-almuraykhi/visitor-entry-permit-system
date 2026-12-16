// Get Permit Details Section
const permitDetails = document.getElementById("permitDetails");


// Retrieve Approved or Used Permit Details
async function loadPermit() {

    clearMessage();

    permitDetails.hidden = true;

    // Get Permit ID
    const permitId = permitDetails.dataset.permitId;

    try {

        // Retrieve Permit from the API
        const data = await apiRequest(`/api/permits/${permitId}`);

        const permit = data.permit;

        // Validate Permit Status
        if (permit.status !== "APPROVED" && permit.status !== "USED") {

            showMessage("Only approved or used permits can be displayed.", "error");
            return;
        }

        // Display Permit Information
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

        // Display the Permit QR Code
document.getElementById("permitQrImage").src =
    `/api/permits/${permitId}/qr`;

// Set the QR Code Download Link
document.getElementById("downloadQrBtn").href =
    `/api/permits/${permitId}/qr?download=1`;
    
        // Show Permit Details
        permitDetails.hidden = false;

    } catch (error) {

        showMessage(error.message, "error");
    }
}


// Load Permit When the Page Opens
loadPermit();