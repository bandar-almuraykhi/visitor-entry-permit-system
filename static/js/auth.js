// Get Authentication Forms
const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");


// Handle Login Form
if (loginForm) {

    loginForm.addEventListener("submit", async function (event) {

        event.preventDefault();
        clearMessage();

        // Get Login Data
        const data = {
            email: document.getElementById("email").value.trim(),
            password: document.getElementById("password").value
        };

        try {

            // Send Login Request
            const result = await apiRequest(
                "/api/auth/login",
                "POST",
                data
            );

            // Redirect User to the Appropriate Dashboard
            redirectByRole(result.role);

        } catch (error) {

            showMessage(error.message, "error");
        }
    });
}


// Handle Registration Form
if (registerForm) {

    registerForm.addEventListener("submit", async function (event) {

        event.preventDefault();
        clearMessage();

        // Get Registration Data
        const fullName = document.getElementById("fullName").value.trim();
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;
        const confirmPassword = document.getElementById("confirmPassword").value;

        // Validate Full Name
        if (!fullName) {

            showMessage("Full name is required.", "error");
            return;
        }

        // Validate Password Length
        if (password.length < 8) {

            showMessage("Password must contain at least 8 characters.", "error");
            return;
        }

        // Validate Password Confirmation
        if (password !== confirmPassword) {

            showMessage("Passwords do not match.", "error");
            return;
        }

        // Prepare Registration Data
        const data = {
            full_name: fullName,
            email: email,
            password: password
        };

        try {

            // Send Registration Request
            const result = await apiRequest(
                "/api/auth/register",
                "POST",
                data
            );

            // Display Success Message
            showMessage(result.message, "success");

            // Reset Registration Form
            registerForm.reset();

            // Redirect to Login Page
            setTimeout(function () {
                window.location.href = "/login";
            }, 1500);

        } catch (error) {

            showMessage(error.message, "error");
        }
    });
}