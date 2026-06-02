// static/script.js – Dynamic front‑end for İmkanlar portal

// Google OAuth Client ID config (User can replace this with their Google Client ID)
const GOOGLE_CLIENT_ID = "1007406636713-9292ls4vmqasj6vrsmth51lm7nk6ffie.apps.googleusercontent.com";

let currentUser = null;

// Fetch opportunities from the FastAPI backend
async function fetchOpportunities(category = "all", query = "") {
  const params = new URLSearchParams({ category, q: query });
  const response = await fetch(`/api/opportunities?${params.toString()}`);
  if (!response.ok) throw new Error("Failed to load opportunities");
  return await response.json();
}

// Render a card for an opportunity with premium structure
function renderCard(item) {
  const tags = item.tags.map(tag => `<span class="tag">${tag}</span>`).join(" ");
  return `
    <div class="card" data-category="${item.category}">
      <div>
        <h3>${item.title}</h3>
        <p>${item.description}</p>
      </div>
      <div>
        <div class="card-meta">
          <span class="card-deadline">Son Tarix: <strong>${item.deadline}</strong></span>
          <a href="${item.link}" target="_blank" rel="noopener" class="card-link">Ətraflı bax <span class="arrow">→</span></a>
        </div>
        <div class="tags">${tags}</div>
      </div>
    </div>`;
}

// Populate the opportunities grid
async function populateGrid(category = "all", query = "") {
  const grid = document.getElementById("opportunitiesGrid");
  grid.innerHTML = `<div class="loading"><div class="spinner"></div><p>Yüklənir…</p></div>`;
  try {
    const data = await fetchOpportunities(category, query);
    const cards = data.map(renderCard).join("");
    grid.innerHTML = cards || "<p class='no-results'>Uyğun nəticə tapılmadı.</p>";
    document.getElementById("countBadge").textContent = `${data.length} imkan`;
    
    // Update live count in Hero stats as well
    const totalCountEl = document.getElementById("totalCount");
    if (totalCountEl) {
      totalCountEl.textContent = data.length;
    }
  } catch (e) {
    grid.innerHTML = `<p class='error'>Yükləmə zamanı xəta: ${e.message}</p>`;
  }
}

// Initialise UI interactions
function initUI() {
  // Tabs
  const tabs = document.querySelectorAll(".tab");
  tabs.forEach(tab => {
    tab.addEventListener("click", () => {
      tabs.forEach(t => t.classList.remove("active"));
      tab.classList.add("active");
      const cat = tab.dataset.cat;
      
      let prettyCat = "Bütün";
      if (cat === "hackathon") prettyCat = "Hackathon";
      else if (cat === "startup") prettyCat = "Startup";
      else if (cat === "staj") prettyCat = "Staj";
      else if (cat === "teqaud") prettyCat = "Təqaüd";
      else if (cat === "konullu") prettyCat = "Könüllü";
      
      document.getElementById("sectionTitle").textContent = `${prettyCat} İmkanları`;
      populateGrid(cat, document.getElementById("searchInput").value.trim());
    });
  });

  // Search
  const searchInput = document.getElementById("searchInput");
  let searchTimeout;
  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => {
      const activeTab = document.querySelector('.tab.active');
      const cat = activeTab ? activeTab.dataset.cat : "all";
      populateGrid(cat, searchInput.value.trim());
    }, 300);
  });

  // Interactive Cursor Light Effect on Cards
  document.addEventListener("mousemove", (e) => {
    const cards = document.querySelectorAll(".card");
    cards.forEach(card => {
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      card.style.setProperty("--x", `${x}px`);
      card.style.setProperty("--y", `${y}px`);
    });
  });

  // Floating navbar shrinking on scroll
  window.addEventListener("scroll", () => {
    const nav = document.getElementById("navbar");
    if (window.scrollY > 50) {
      nav.style.top = "0.5rem";
      nav.style.background = "rgba(9, 9, 22, 0.85)";
      nav.style.borderRadius = "24px";
      nav.style.width = "calc(100% - 2rem)";
    } else {
      nav.style.top = "1.5rem";
      nav.style.background = "rgba(9, 9, 22, 0.4)";
      nav.style.borderRadius = "50px";
      nav.style.width = "calc(100% - 4rem)";
    }
  });

  // User Profile Dropdown Toggle
  const userAvatar = document.getElementById("userAvatar");
  const profileDropdown = document.getElementById("profileDropdown");
  if (userAvatar && profileDropdown) {
    userAvatar.addEventListener("click", (e) => {
      e.stopPropagation();
      profileDropdown.classList.toggle("show");
    });
    document.addEventListener("click", () => {
      profileDropdown.classList.remove("show");
    });
  }

  // Logout Trigger
  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", logout);
  }

  // Initialise Google Sign-In & Load Stats
  initGoogleAuth();
  if (window.googleLibraryLoaded) {
    initGoogleAuth();
  }
  checkUserSession();
  loadStats();

  // Initial load (all)
  populateGrid();
}

// Google Auth Initialization
function initGoogleAuth() {
  const loginBtn = document.getElementById("loginBtn");
  const lockLoginBtn = document.getElementById("lockLoginBtn");
  
  const googleNavbarLoginBtn = document.getElementById("googleNavbarLoginBtn");
  const googleLockLoginBtn = document.getElementById("googleLockLoginBtn");

  if (!loginBtn || !googleNavbarLoginBtn) {
    return; // DOM not ready yet
  }

  const isLocalTest = GOOGLE_CLIENT_ID.startsWith("YOUR_GOOGLE_CLIENT_ID") || GOOGLE_CLIENT_ID === "";

  // Bind click logic to our fallback/custom buttons
  const triggerGoogleLogin = () => {
    if (isLocalTest) {
      console.log("Simulating local test login...");
      handleGoogleCredentialResponse({ credential: "simulated_local_test_token" });
    } else {
      if (typeof google !== 'undefined' && google.accounts) {
        google.accounts.id.prompt((notification) => {
          if (notification.isNotDisplayed() || notification.isSkippedMoment()) {
            console.log("Prompt not displayed or skipped.");
          }
        });
      } else {
        alert("Google Sign-In kitabxanası hələ yüklənməyib. Zəhmət olmasa bir az gözləyin və ya səhifəni yeniləyin.");
      }
    }
  };

  loginBtn.onclick = triggerGoogleLogin;
  lockLoginBtn.onclick = triggerGoogleLogin;

  const showLoginContainers = !currentUser;

  if (isLocalTest) {
    loginBtn.style.display = showLoginContainers ? "inline-flex" : "none";
    lockLoginBtn.style.display = showLoginContainers ? "inline-flex" : "none";
    googleNavbarLoginBtn.style.display = "none";
    googleLockLoginBtn.style.display = "none";
  } else {
    // Check if Google SDK is loaded
    if (typeof google !== 'undefined' && google.accounts) {
      loginBtn.style.display = "none";
      lockLoginBtn.style.display = "none";
      googleNavbarLoginBtn.style.display = showLoginContainers ? "block" : "none";
      googleLockLoginBtn.style.display = showLoginContainers ? "inline-block" : "none";

      google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: handleGoogleCredentialResponse,
        auto_select: false,
        cancel_on_tap_outside: true
      });
      
      google.accounts.id.renderButton(googleNavbarLoginBtn, {
        theme: "filled_black",
        size: "medium",
        type: "standard",
        shape: "pill",
        text: "continue_with",
        logo_alignment: "left",
        width: "200"
      });
      
      google.accounts.id.renderButton(googleLockLoginBtn, {
        theme: "filled_black",
        size: "large",
        type: "standard",
        shape: "pill",
        text: "continue_with",
        logo_alignment: "center",
        width: "320"
      });
    } else {
      // Fallback to custom buttons if SDK failed to load
      loginBtn.style.display = showLoginContainers ? "inline-flex" : "none";
      lockLoginBtn.style.display = showLoginContainers ? "inline-flex" : "none";
      googleNavbarLoginBtn.style.display = "none";
      googleLockLoginBtn.style.display = "none";
    }
  }
}

// Define global callback for Google Identity Services async loading
window.onGoogleLibraryLoad = initGoogleAuth;

// Google credential callback
async function handleGoogleCredentialResponse(response) {
  try {
    const res = await fetch("/api/auth/google", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ credential: response.credential })
    });
    const data = await res.json();
    if (data.success) {
      showUserProfile(data.user);
      loadStats();
    } else {
      console.error("Auth verification failed:", data.message);
      alert("Giriş doğrulanması zamanı xəta baş verdi: " + data.message);
    }
  } catch (err) {
    console.error("Error verifying token:", err);
    alert("Giriş zamanı şəbəkə xətası baş verdi: " + err.message);
  }
}

// Check session status
async function checkUserSession() {
  try {
    const res = await fetch("/api/auth/me");
    const data = await res.json();
    if (data.authenticated) {
      showUserProfile(data.user);
    } else {
      showLoginButton();
    }
  } catch (err) {
    console.error("Session check error:", err);
    showLoginButton();
  }
}

// Logout session
async function logout() {
  try {
    await fetch("/api/auth/logout", { method: "POST" });
    showLoginButton();
    google.accounts.id.disableAutoSelect();
    loadStats();
  } catch (err) {
    console.error("Logout failed:", err);
  }
}

// UI State Switchers
function showUserProfile(user) {
  currentUser = user;
  const loginBtn = document.getElementById("loginBtn");
  const userProfileMenu = document.getElementById("userProfileMenu");
  const userAvatar = document.getElementById("userAvatar");
  const userName = document.getElementById("userName");
  const googleNavbarLoginBtn = document.getElementById("googleNavbarLoginBtn");
  
  const lockLoginBtn = document.getElementById("lockLoginBtn");
  const googleLockLoginBtn = document.getElementById("googleLockLoginBtn");

  if (loginBtn) loginBtn.style.display = "none";
  if (googleNavbarLoginBtn) googleNavbarLoginBtn.style.display = "none";
  if (lockLoginBtn) lockLoginBtn.style.display = "none";
  if (googleLockLoginBtn) googleLockLoginBtn.style.display = "none";
  
  if (userProfileMenu) userProfileMenu.style.display = "flex";
  if (userAvatar) userAvatar.src = user.picture || "https://www.gravatar.com/avatar/?d=mp";
  if (userName) userName.textContent = user.name;

  // Show opportunities list
  const opportunities = document.getElementById("opportunities");
  const opportunitiesSection = document.getElementById("opportunitiesSection");
  const authLockSection = document.getElementById("authLockSection");

  if (opportunities) opportunities.style.display = "block";
  if (opportunitiesSection) opportunitiesSection.style.display = "block";
  if (authLockSection) authLockSection.style.display = "none";
}

// Show login layout
function showLoginButton() {
  currentUser = null;
  const loginBtn = document.getElementById("loginBtn");
  const userProfileMenu = document.getElementById("userProfileMenu");
  const googleNavbarLoginBtn = document.getElementById("googleNavbarLoginBtn");
  
  const lockLoginBtn = document.getElementById("lockLoginBtn");
  const googleLockLoginBtn = document.getElementById("googleLockLoginBtn");

  const isLocalTest = GOOGLE_CLIENT_ID.startsWith("YOUR_GOOGLE_CLIENT_ID") || GOOGLE_CLIENT_ID === "";

  if (isLocalTest) {
    if (loginBtn) loginBtn.style.display = "inline-flex";
    if (googleNavbarLoginBtn) googleNavbarLoginBtn.style.display = "none";
    if (lockLoginBtn) lockLoginBtn.style.display = "inline-flex";
    if (googleLockLoginBtn) googleLockLoginBtn.style.display = "none";
  } else {
    if (typeof google !== 'undefined' && google.accounts) {
      if (loginBtn) loginBtn.style.display = "none";
      if (googleNavbarLoginBtn) googleNavbarLoginBtn.style.display = "block";
      if (lockLoginBtn) lockLoginBtn.style.display = "none";
      if (googleLockLoginBtn) googleLockLoginBtn.style.display = "inline-block";
    } else {
      if (loginBtn) loginBtn.style.display = "inline-flex";
      if (googleNavbarLoginBtn) googleNavbarLoginBtn.style.display = "none";
      if (lockLoginBtn) lockLoginBtn.style.display = "inline-flex";
      if (googleLockLoginBtn) googleLockLoginBtn.style.display = "none";
    }
  }

  if (userProfileMenu) userProfileMenu.style.display = "none";

  // Hide opportunities list until authenticated
  const opportunities = document.getElementById("opportunities");
  const opportunitiesSection = document.getElementById("opportunitiesSection");
  const authLockSection = document.getElementById("authLockSection");

  if (opportunities) opportunities.style.display = "none";
  if (opportunitiesSection) opportunitiesSection.style.display = "none";
  if (authLockSection) authLockSection.style.display = "block";
}

// Load statistics dynamically from server
async function loadStats() {
  try {
    const res = await fetch("/api/stats");
    const data = await res.json();

    const statOpps = document.getElementById("statOpps");
    if (statOpps) statOpps.textContent = data.opportunities_count + "+";

    const statUsers = document.getElementById("statUsers");
    if (statUsers) statUsers.textContent = data.active_users_count.toLocaleString();

    // Also update Hero statistics counts
    const totalCount = document.getElementById("totalCount");
    if (totalCount) totalCount.textContent = data.opportunities_count;
  } catch (err) {
    console.error("Failed to load stats:", err);
  }
}

document.addEventListener("DOMContentLoaded", initUI);

