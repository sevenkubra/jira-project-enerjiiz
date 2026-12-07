// Enerjiİz Ortak Yapılandırma ve Navigasyon Yardımcıları
const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

const STORAGE_KEYS = {
  TOKEN: "enerjiiz_token",
  ROLE: "enerjiiz_role",
  USER_EMAIL: "enerjiiz_email"
};

// Oturum bilgilerini kaydet / oku / temizle
function saveSession(token, role, email = "") {
  localStorage.setItem(STORAGE_KEYS.TOKEN, token);
  localStorage.setItem(STORAGE_KEYS.ROLE, role);
  if (email) localStorage.setItem(STORAGE_KEYS.USER_EMAIL, email);
}

function getSession() {
  return {
    token: localStorage.getItem(STORAGE_KEYS.TOKEN),
    role: localStorage.getItem(STORAGE_KEYS.ROLE) || "GUEST",
    email: localStorage.getItem(STORAGE_KEYS.USER_EMAIL) || ""
  };
}

function clearSession() {
  localStorage.removeItem(STORAGE_KEYS.TOKEN);
  localStorage.removeItem(STORAGE_KEYS.ROLE);
  localStorage.removeItem(STORAGE_KEYS.USER_EMAIL);
}

// Rol bazlı ana navigasyon menüsünü günceller
// Kural: EXECUTIVE rolü veri yükleme (upload.html) seçeneğini görmez
function renderRoleNavigation() {
  const { role } = getSession();
  const uploadLinks = document.querySelectorAll('[data-nav="upload"]');
  const roleBadges = document.querySelectorAll('[data-role-badge]');

  uploadLinks.forEach((link) => {
    if (role === "EXECUTIVE") {
      link.classList.add("hidden");
    } else {
      link.classList.remove("hidden");
    }
  });

  const roleLabels = {
    ENGINEER: "Saha Mühendisi",
    ADMIN: "Sistem Yöneticisi",
    EXECUTIVE: "Yönetici (Executive)",
    GUEST: "Misafir"
  };

  roleBadges.forEach((badge) => {
    badge.textContent = roleLabels[role] || role;
  });
}