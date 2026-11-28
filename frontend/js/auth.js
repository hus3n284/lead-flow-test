function showMessage(text, type) {
    const box = document.getElementById("message");
    box.textContent = text;
    box.className = "message " + type;
  }
  
  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = loginForm.querySelector("button");
      btn.disabled = true;
      try {
        await API.login(
          document.getElementById("email").value.trim(),
          document.getElementById("password").value
        );
        window.location.href = "discover.html";
      } catch (err) {
        showMessage(err.message, "error");
      } finally {
        btn.disabled = false;
      }
    });
  }
  
  const registerForm = document.getElementById("registerForm");
  if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = registerForm.querySelector("button");
      btn.disabled = true;
      try {
        await API.register(
          document.getElementById("name").value.trim(),
          document.getElementById("email").value.trim(),
          document.getElementById("password").value
        );
        showMessage("Account created. Redirecting to login...", "success");
        setTimeout(() => window.location.href = "index.html", 1200);
      } catch (err) {
        showMessage(err.message, "error");
        btn.disabled = false;
      }
    });
  }