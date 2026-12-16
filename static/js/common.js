// Send Requests to the REST API
async function apiRequest(url, method = "GET", data = null) {

    const options = {
        method: method,
        credentials: "same-origin",
        headers: {
            "Accept": "application/json"
        }
    };

    // Add JSON Body When Required
    if (data !== null) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(data);
    }

    // Send Request and Handle Network Errors
    let response;

    try {
        response = await fetch(url, options);
    } catch (error) {
        throw new Error("Unable to connect to the server. Please try again.");
    }

    // Read and Validate JSON Response
    let result;

    try {
        result = await response.json();
    } catch (error) {
        throw new Error("Invalid server response. Please try again.");
    }

    // Handle API Errors
    if (!response.ok || !result.success) {
        throw new Error(
            result.error?.message || "Something went wrong."
        );
    }

    return result.data;
}


// Display Success or Error Messages
function showMessage(message, type = "success") {

    const messageBox = document.getElementById("message");

    messageBox.textContent = message;
    messageBox.className = `message ${type}`;
    messageBox.hidden = false;
}


// Clear Messages
function clearMessage() {

    const messageBox = document.getElementById("message");

    messageBox.textContent = "";
    messageBox.hidden = true;
}


// Redirect User Based on Role
function redirectByRole(role) {

    switch (role) {

        case "visitor":
            window.location.href = "/visitor";
            break;

        case "admin":
            window.location.href = "/admin";
            break;

        case "security_guard":
            window.location.href = "/security";
            break;

        default:
            showMessage("Invalid user role.", "error");
    }
}


// Handle Logout
const logoutBtn = document.getElementById("logoutBtn");

if (logoutBtn) {

    logoutBtn.addEventListener("click", async function () {

        clearMessage();

        try {

            await apiRequest("/api/auth/logout", "POST");

            window.location.href = "/login";

        } catch (error) {

            showMessage(error.message, "error");
        }
    });
}