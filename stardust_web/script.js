document.addEventListener("DOMContentLoaded", () => {
  const navLinksList = document.querySelectorAll(".nav-links a");
  const navLinksContainer = document.getElementById("navLinks");
  const menuToggle = document.getElementById("menuToggle");
  const teamImages = document.querySelectorAll(".member-img, .team-img");

  // Auth Modal Elemanları
  const authModal = document.getElementById("authModal");
  const openAuthBtn = document.getElementById("openAuthBtn");
  const heroAuthBtn = document.getElementById("heroAuthBtn");
  const closeAuthBtn = document.getElementById("closeAuthBtn");

  const tabLoginBtn = document.getElementById("tabLoginBtn");
  const tabRegisterBtn = document.getElementById("tabRegisterBtn");
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");

  // KVKK & Yasal Modal Elemanları
  const kvkkModal = document.getElementById("kvkkModal");
  const openKvkkBtn = document.getElementById("openKvkkBtn");
  const openTermsBtn = document.getElementById("openTermsBtn");
  const openInfoBtn = document.getElementById("openInfoBtn");
  const closeKvkkBtn = document.getElementById("closeKvkkBtn");

  const tabKvkkBtn = document.getElementById("tabKvkkBtn");
  const tabTermsBtn = document.getElementById("tabTermsBtn");
  const tabInfoBtn = document.getElementById("tabInfoBtn");

  const kvkkText = document.getElementById("kvkkText");
  const termsText = document.getElementById("termsText");
  const infoText = document.getElementById("infoText");

  const esc = (s) =>
    String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // 1. Ziyaretçi Sayacı Kaydı (Günlük / Haftalık / Aylık Analitik İçin)
  (async function trackSiteVisit() {
    try {
      let visitorId = localStorage.getItem("stardust_visitor_id");
      if (!visitorId) {
        visitorId = "v_" + Math.random().toString(36).slice(2) + Date.now();
        localStorage.setItem("stardust_visitor_id", visitorId);
      }
      await fetch("/api/visit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ visitorId }),
      });
    } catch (_) {}
  })();

  // 2. Admin Panelinden Gelen Metinleri ve Duyuruları Yükle
  (async function loadDynamicSiteContent() {
    try {
      const res = await fetch("/api/public-site");
      if (!res.ok) return;
      const { settings, announcements } = await res.json();

      if (settings) {
        const heroH1 = document.querySelector(".hero h1");
        const heroSub = document.querySelector(".hero-subtitle");
        const heroTxt = document.querySelector(".hero-text");
        const aboutPs = document.querySelectorAll("#hakkimizda .about-card p");

        if (heroH1 && settings.hero_title) heroH1.textContent = settings.hero_title;
        if (heroSub && settings.hero_subtitle) heroSub.textContent = settings.hero_subtitle;
        if (heroTxt && settings.hero_text) heroTxt.textContent = settings.hero_text;
        if (aboutPs[0] && settings.about_p1) aboutPs[0].textContent = settings.about_p1;
        if (aboutPs[1] && settings.about_p2) aboutPs[1].textContent = settings.about_p2;
      }

      if (announcements && announcements.length > 0) {
        // Hero altında canlı duyuru şeridi göster
        const heroSection = document.querySelector(".hero");
        if (heroSection && !document.getElementById("liveAnnouncementBar")) {
          const latest = announcements[0];
          const bar = document.createElement("div");
          bar.id = "liveAnnouncementBar";
          bar.style.cssText =
            "background:rgba(0,210,255,0.12);border-bottom:1px solid rgba(0,210,255,0.35);padding:10px 16px;text-align:center;font-size:0.92rem;color:#f8fafc;";
          bar.innerHTML = `<strong style="color:#00d2ff">[${esc(latest.tag)}] ${esc(latest.title)}:</strong> ${esc(latest.content)}`;
          heroSection.insertAdjacentElement("afterend", bar);
        }

        // Haberler slider'ının başına admin duyurularını da ekle
        const sliderWrapper = document.getElementById("newsSlider");
        if (sliderWrapper) {
          const annSlides = announcements
            .map(
              (a) => `
            <div class="slide">
              <div class="slide-image">
                <img src="img/logo.jpg" alt="${esc(a.title)}" />
              </div>
              <div class="slide-content">
                <span class="tag tag-green">${esc(a.tag)}</span>
                <h3>${esc(a.title)}</h3>
                <p>${esc(a.content)}</p>
              </div>
            </div>`
            )
            .join("");
          sliderWrapper.insertAdjacentHTML("afterbegin", annSlides);
        }
      }
    } catch (_) {}
  })();

  // 3. Oturum Durumuna Göre Üst Menüyü Güncelle (Admin Paneli Geçişi)
  function updateAuthUI() {
    const loggedUser = localStorage.getItem("stardust_user");
    if (loggedUser && openAuthBtn) {
      openAuthBtn.textContent = `Admin Paneli (@${loggedUser})`;
      openAuthBtn.onclick = () => {
        window.location.href = "/admin";
      };

      if (heroAuthBtn) {
        heroAuthBtn.textContent = "Yönetim Paneline Git";
        heroAuthBtn.onclick = () => {
          window.location.href = "/admin";
        };
      }
    }
  }
  updateAuthUI();

  // Mobil Menü
  const closeMenu = () => {
    if (navLinksContainer && navLinksContainer.classList.contains("active")) {
      navLinksContainer.classList.remove("active");
    }
  };

  if (menuToggle) {
    menuToggle.addEventListener("click", () => {
      navLinksContainer.classList.toggle("active");
    });
  }

  navLinksList.forEach((link) => link.addEventListener("click", closeMenu));

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeMenu();
      if (authModal) {
        authModal.style.display = "none";
        authModal.setAttribute("aria-hidden", "true");
      }
      if (kvkkModal) {
        kvkkModal.style.display = "none";
        kvkkModal.setAttribute("aria-hidden", "true");
      }
    }
  });

  teamImages.forEach((image) => {
    const showImage = () => image.classList.add("is-loaded");
    image.addEventListener("load", showImage);
    image.addEventListener("error", () => image.classList.add("has-error"));
    if (image.complete && image.naturalWidth > 0) showImage();
  });

  const openModal = (e) => {
    if (localStorage.getItem("stardust_user")) {
      window.location.href = "/admin";
      return;
    }
    if (e) e.preventDefault();
    if (authModal) {
      authModal.style.display = "flex";
      authModal.setAttribute("aria-hidden", "false");
    }
  };

  if (openAuthBtn && !localStorage.getItem("stardust_user")) openAuthBtn.addEventListener("click", openModal);
  if (heroAuthBtn && !localStorage.getItem("stardust_user")) heroAuthBtn.addEventListener("click", openModal);

  if (closeAuthBtn) {
    closeAuthBtn.addEventListener("click", () => {
      authModal.style.display = "none";
      authModal.setAttribute("aria-hidden", "true");
    });
  }

  const openLegalModal = (tabName) => {
    if (kvkkModal) {
      kvkkModal.style.display = "flex";
      kvkkModal.setAttribute("aria-hidden", "false");
      if (tabName === "kvkk" && tabKvkkBtn) tabKvkkBtn.click();
      if (tabName === "terms" && tabTermsBtn) tabTermsBtn.click();
      if (tabName === "info" && tabInfoBtn) tabInfoBtn.click();
    }
  };

  if (openKvkkBtn) openKvkkBtn.addEventListener("click", () => openLegalModal("kvkk"));
  if (openTermsBtn) openTermsBtn.addEventListener("click", () => openLegalModal("terms"));
  if (openInfoBtn) openInfoBtn.addEventListener("click", () => openLegalModal("info"));

  if (closeKvkkBtn) {
    closeKvkkBtn.addEventListener("click", () => {
      kvkkModal.style.display = "none";
      kvkkModal.setAttribute("aria-hidden", "true");
    });
  }

  window.addEventListener("click", (e) => {
    if (e.target === authModal) {
      authModal.style.display = "none";
      authModal.setAttribute("aria-hidden", "true");
    }
    if (e.target === kvkkModal) {
      kvkkModal.style.display = "none";
      kvkkModal.setAttribute("aria-hidden", "true");
    }
  });

  if (tabKvkkBtn && tabTermsBtn && tabInfoBtn) {
    tabKvkkBtn.addEventListener("click", () => {
      tabKvkkBtn.classList.add("active");
      tabTermsBtn.classList.remove("active");
      tabInfoBtn.classList.remove("active");
      if (kvkkText) kvkkText.classList.add("active");
      if (termsText) termsText.classList.remove("active");
      if (infoText) infoText.classList.remove("active");
    });
    tabTermsBtn.addEventListener("click", () => {
      tabTermsBtn.classList.add("active");
      tabKvkkBtn.classList.remove("active");
      tabInfoBtn.classList.remove("active");
      if (termsText) termsText.classList.add("active");
      if (kvkkText) kvkkText.classList.remove("active");
      if (infoText) infoText.classList.remove("active");
    });
    tabInfoBtn.addEventListener("click", () => {
      tabInfoBtn.classList.add("active");
      tabKvkkBtn.classList.remove("active");
      tabTermsBtn.classList.remove("active");
      if (infoText) infoText.classList.add("active");
      if (kvkkText) kvkkText.classList.remove("active");
      if (termsText) termsText.classList.remove("active");
    });
  }

  if (tabLoginBtn && tabRegisterBtn) {
    tabLoginBtn.addEventListener("click", () => {
      tabLoginBtn.classList.add("active");
      tabRegisterBtn.classList.remove("active");
      loginForm.classList.add("active");
      registerForm.classList.remove("active");
    });
    tabRegisterBtn.addEventListener("click", () => {
      tabRegisterBtn.classList.add("active");
      tabLoginBtn.classList.remove("active");
      registerForm.classList.add("active");
      loginForm.classList.remove("active");
    });
  }

  // Kayıt Ol -> Doğrudan Admin Paneline Yönlendir
  if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const username = document.getElementById("regUsername").value.trim();
      const password = document.getElementById("regPassword").value.trim();

      try {
        const response = await fetch("/api/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password }),
        });
        const data = await response.json();

        if (response.ok) {
          localStorage.setItem("stardust_user", data.username);
          localStorage.setItem("stardust_role", data.role || "Üye");
          window.location.href = "/admin";
        } else {
          alert("Hata: " + (data.error || "Kayıt işlemi başarısız."));
        }
      } catch (err) {
        alert("Sunucuyla bağlantı kurulamadı.");
      }
    });
  }

  // Giriş Yap -> Doğrudan Admin Paneline Yönlendir
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const username = document.getElementById("loginUsername").value.trim();
      const password = document.getElementById("loginPassword").value.trim();

      try {
        const response = await fetch("/api/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password }),
        });
        const data = await response.json();

        if (response.ok) {
          localStorage.setItem("stardust_user", data.username);
          localStorage.setItem("stardust_role", data.role || "Üye");
          window.location.href = "/admin";
        } else {
          alert("Hata: " + (data.error || "Giriş başarısız."));
        }
      } catch (err) {
        alert("Sunucuyla bağlantı kurulamadı.");
      }
    });
  }

  // İletişim Formu
  const contactForm = document.getElementById("contactForm");
  if (contactForm) {
    contactForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = document.getElementById("contactName").value.trim();
      const email = document.getElementById("contactEmail").value.trim();
      const message = document.getElementById("contactMessage").value.trim();

      try {
        const response = await fetch("/api/contact", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name, email, message }),
        });
        const data = await response.json();

        if (response.ok) {
          alert(data.message || "Mesajınız başarıyla iletildi!");
          contactForm.reset();
        } else {
          alert("Hata: " + (data.error || "Mesaj gönderilemedi."));
        }
      } catch (err) {
        alert("Sunucuyla bağlantı kurulamadı.");
      }
    });
  }

  // Çerez Bandı
  const cookieBanner = document.getElementById("cookieBanner");
  const acceptCookiesBtn = document.getElementById("acceptCookiesBtn");
  const openKvkkFromCookie = document.getElementById("openKvkkFromCookie");

  if (cookieBanner && !localStorage.getItem("stardust_cookie_consent")) {
    cookieBanner.style.display = "block";
  }
  if (acceptCookiesBtn) {
    acceptCookiesBtn.addEventListener("click", () => {
      localStorage.setItem("stardust_cookie_consent", "accepted");
      if (cookieBanner) cookieBanner.style.display = "none";
    });
  }
  if (openKvkkFromCookie) {
    openKvkkFromCookie.addEventListener("click", () => openLegalModal("info"));
  }

  // Slider
  const sliderWrapper = document.getElementById("newsSlider");
  const prevBtn = document.getElementById("prevSlideBtn");
  const nextBtn = document.getElementById("nextSlideBtn");
  const dots = document.querySelectorAll(".dot");

  if (sliderWrapper) {
    let currentSlide = 0;
    let slideInterval;

    const getSlidesCount = () => document.querySelectorAll("#newsSlider .slide").length;

    const updateSlider = (index) => {
      const total = getSlidesCount();
      if (!total) return;
      currentSlide = (index + total) % total;
      sliderWrapper.style.transform = `translateX(-${currentSlide * 100}%)`;
      dots.forEach((dot, idx) => dot.classList.toggle("active", idx === currentSlide));
    };

    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        updateSlider(currentSlide + 1);
        clearInterval(slideInterval);
        slideInterval = setInterval(() => updateSlider(currentSlide + 1), 5000);
      });
    }
    if (prevBtn) {
      prevBtn.addEventListener("click", () => {
        updateSlider(currentSlide - 1);
        clearInterval(slideInterval);
        slideInterval = setInterval(() => updateSlider(currentSlide + 1), 5000);
      });
    }
    dots.forEach((dot) => {
      dot.addEventListener("click", (e) => {
        updateSlider(parseInt(e.target.getAttribute("data-slide"), 10));
      });
    });

    slideInterval = setInterval(() => updateSlider(currentSlide + 1), 5000);
  }
});