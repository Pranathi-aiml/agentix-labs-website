/* AGENTIX LABS - shared header/footer, official logo support, auth nav, and API integration */
(function () {
  "use strict";

  const COMPANY = {
    name: "AGENTIX LABS",
    tagline: "Powering with AI.",
    email: "contact.agentixlabs@gmail.com",
    phone: "+91 9347176017",
    address: "Karimnagar, Telangana, India",
    social: {
      Instagram: "https://www.instagram.com/agentix_labs?gwpx=MXB6enN3eDdlbnExZw=="
    }
  };

  const NAV_ITEMS = [
    { href: "/index.html", match: "index.html", label: "Home" },
    { href: "/about.html", match: "about.html", label: "About" },
    { href: "/services.html", match: "services.html", label: "Services" },
    { href: "/portfolio.html", match: "portfolio.html", label: "Our Work" },
    { href: "/contact.html", match: "contact.html", label: "Contact" }
  ];

  const ICON_PATHS = {
    web: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M7 6.5h.01M10 6.5h.01"/>',
    landing: '<path d="M4 4h16v10H4zM8 20h8M12 14v6"/><path d="m9 9 2 2 4-4"/>',
    ai: '<rect x="5" y="7" width="14" height="11" rx="3"/><path d="M12 7V3M9 12h.01M15 12h.01M9 15.5h6"/>',
    marketing: '<path d="M3 17 9 11l4 4 8-8"/><path d="M15 7h6v6"/>',
    automation: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
    price: '<path d="M6 4h12M6 9h12M9 4c6 0 6 10 0 10H6l8 6"/>',
    local: '<path d="M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    simple: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    support: '<path d="M4 13v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="13" width="4" height="6" rx="1"/><rect x="17" y="13" width="4" height="6" rx="1"/>'
  };

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function renderIcon(name) {
    return (
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      (ICON_PATHS[name] || "") +
      "</svg>"
    );
  }

  const BRAND_LOGO_IMG = '<img class="brand-logo-img" src="/images/agentix-labs-logo.png" width="1134" height="720" alt="Agentix Labs - Powering with AI">';

  function getCurrentPage() {
    const cleanPath = location.pathname.replace(/\/+$/, "");
    const raw = cleanPath.split("/").pop() || "index.html";
    if (raw === "login" || raw === "register" || raw === "dashboard") {
      return raw;
    }
    return raw.includes(".") ? raw : raw + ".html";
  }

  const currentPage = getCurrentPage();

  function buildNavLinks(includeAuth) {
    const core = NAV_ITEMS.map(function (item) {
      const isCurrent = item.match === currentPage;
      const currentAttr = isCurrent ? ' aria-current="page"' : "";
      return '<li><a href="' + item.href + '"' + currentAttr + ">" + item.label + "</a></li>";
    }).join("");

    if (!includeAuth) return core;

    const authLinks =
      '<li class="nav-auth-slot"><a class="nav-auth-link" href="/login"' + (currentPage === "login" ? ' aria-current="page"' : "") + ">Login</a></li>" +
      '<li class="nav-auth-cta-slot"><a class="nav-cta" href="/register"' + (currentPage === "register" ? ' aria-current="page"' : "") + ">Register</a></li>";
    return core + authLinks;
  }

  function buildSocialItems(socialMap) {
    return Object.entries(socialMap)
      .filter(function (entry) {
        return Boolean((entry[1] || "").trim());
      })
      .map(function (entry) {
        const label = entry[0];
        const url = entry[1].trim();
        const text = label === "Instagram" ? "Instagram (@agentix_labs)" : label;
        return '<li><a href="' + escapeHtml(url) + '" target="_blank" rel="noopener noreferrer">' + escapeHtml(text) + "</a></li>";
      })
      .join("");
  }

  // ---------- Inject shared header & footer ----------
  const headerMount = document.getElementById("site-header");
  if (headerMount) {
    headerMount.outerHTML =
      '<header class="site-header">' +
      '<nav class="container nav" aria-label="Main navigation">' +
      '<a class="logo" href="/" aria-label="Agentix Labs home">' + BRAND_LOGO_IMG + "</a>" +
      '<button class="nav-toggle" type="button" aria-expanded="false" aria-controls="nav-links" aria-label="Open navigation menu">&#9776; Menu</button>' +
      '<ul class="nav-links" id="nav-links">' + buildNavLinks(true) + "</ul>" +
      "</nav>" +
      "</header>";
  }

  const footerMount = document.getElementById("site-footer");
  if (footerMount) {
    footerMount.outerHTML =
      '<footer class="site-footer">' +
      '<div class="container">' +
      '<div class="footer-grid">' +
      '<div><a class="logo" href="/" aria-label="Agentix Labs home">' + BRAND_LOGO_IMG + "</a>" +
      '<p id="footer-tagline" class="footer-tagline">' + escapeHtml(COMPANY.tagline) + "</p></div>" +
      '<div><h3>Explore</h3><ul>' + buildNavLinks(false) +
      '<li><a href="/login">Client Login</a></li>' +
      '<li><a href="/register">Create Account</a></li>' +
      "</ul></div>" +
      '<div><h3>Contact</h3><ul id="footer-contact-list">' +
      '<li><a id="footer-email" href="mailto:' + escapeHtml(COMPANY.email) + '">' + escapeHtml(COMPANY.email) + "</a></li>" +
      '<li><a id="footer-phone" href="tel:' + escapeHtml(COMPANY.phone.replace(/\s+/g, "")) + '">' + escapeHtml(COMPANY.phone) + "</a></li>" +
      buildSocialItems(COMPANY.social) +
      "</ul></div>" +
      "</div>" +
      '<div class="footer-bottom">' +
      '<span id="footer-copyright">&copy; ' + new Date().getFullYear() + " Agentix Labs. All rights reserved.</span>" +
      "<span>Powering with AI.</span>" +
      "</div>" +
      "</div>" +
      "</footer>";
  }

  document.querySelectorAll("[data-icon]").forEach(function (el) {
    el.innerHTML = renderIcon(el.dataset.icon);
  });

  // ---------- Mobile navigation ----------
  const siteHeader = document.querySelector(".site-header");
  const navToggle = document.querySelector(".nav-toggle");
  const navMenu = document.getElementById("nav-links");

  if (siteHeader && navToggle && navMenu) {
    const setMenuOpen = function (isOpen) {
      navMenu.classList.toggle("open", isOpen);
      navToggle.setAttribute("aria-expanded", String(isOpen));
      navToggle.setAttribute("aria-label", isOpen ? "Close navigation menu" : "Open navigation menu");
      navToggle.innerHTML = isOpen ? "&#10005; Close" : "&#9776; Menu";
    };

    navToggle.addEventListener("click", function () {
      setMenuOpen(!navMenu.classList.contains("open"));
    });

    navMenu.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        setMenuOpen(false);
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && navMenu.classList.contains("open")) {
        setMenuOpen(false);
        navToggle.focus();
      }
    });

    document.addEventListener("click", function (event) {
      if (navMenu.classList.contains("open") && !siteHeader.contains(event.target)) {
        setMenuOpen(false);
      }
    });

    window.addEventListener("resize", function () {
      if (window.innerWidth > 1080 && navMenu.classList.contains("open")) {
        setMenuOpen(false);
      }
    });
  }

  // ---------- Sync navbar session state ----------
  if (location.protocol !== "file:") {
    fetch("/api/auth/session")
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (data) {
        if (!data || !data.ok || !data.authenticated) return;
        const authSlot = document.querySelector(".nav-auth-slot");
        const ctaSlot = document.querySelector(".nav-auth-cta-slot");
        if (authSlot) {
          authSlot.innerHTML = '<a class="nav-cta" href="/dashboard"' + (currentPage === "dashboard" ? ' aria-current="page"' : "") + ">Dashboard</a>";
        }
        if (ctaSlot) {
          ctaSlot.remove();
        }
      })
      .catch(function () { });
  }

  // ---------- Hydrate public branding & official logo from Flask API ----------
  if (location.protocol !== "file:") {
    fetch("/api/branding")
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (data) {
        if (!data || !data.ok || !data.branding) return;
        const b = data.branding;

        if (b.logo_url) {
          document.querySelectorAll(".brand-logo-img").forEach(function (img) {
            img.src = "/" + b.logo_url.replace(/^\/+/, "");
          });
        }
        if (b.favicon_url) {
          const iconLink = document.querySelector('link[rel="icon"]');
          if (iconLink) iconLink.href = "/" + b.favicon_url.replace(/^\/+/, "");
        }

        const social = {
          Instagram: (b.instagram_url || COMPANY.social.Instagram || "").trim()
        };

        const footerTagline = document.getElementById("footer-tagline");
        if (footerTagline && b.tagline) footerTagline.textContent = b.tagline;

        const footerCopy = document.getElementById("footer-copyright");
        if (footerCopy && b.company_name) {
          footerCopy.textContent = "\u00A9 " + new Date().getFullYear() + " " + b.company_name + ". All rights reserved.";
        }

        const footerContactList = document.getElementById("footer-contact-list");
        if (footerContactList) {
          footerContactList.innerHTML =
            '<li><a href="mailto:' + escapeHtml(b.contact_email) + '">' + escapeHtml(b.contact_email) + "</a></li>" +
            '<li><a href="tel:' + escapeHtml(b.contact_phone.replace(/\s+/g, "")) + '">' + escapeHtml(b.contact_phone) + "</a></li>" +
            buildSocialItems(social);
        }

        const contactEmail = document.getElementById("contact-email");
        if (contactEmail && b.contact_email) {
          contactEmail.textContent = b.contact_email;
          if (contactEmail.tagName === "A") {
            contactEmail.setAttribute("href", "mailto:" + b.contact_email);
          }
          contactEmail.classList.remove("ph");
        }
        const contactPhone = document.getElementById("contact-phone");
        if (contactPhone && b.contact_phone) {
          contactPhone.textContent = b.contact_phone;
          if (contactPhone.tagName === "A") {
            contactPhone.setAttribute("href", "tel:" + b.contact_phone.replace(/\s+/g, ""));
          }
          contactPhone.classList.remove("ph");
        }
        const contactAddress = document.getElementById("contact-address");
        if (contactAddress && b.office_address) {
          contactAddress.textContent = b.office_address;
          if (!b.office_address.startsWith("[")) contactAddress.classList.remove("ph");
        }
        const contactSocial = document.getElementById("contact-social-list");
        if (contactSocial) {
          contactSocial.innerHTML = buildSocialItems(social);
        }
      })
      .catch(function () { });
  }

  // ---------- Portfolio projects (hydrate Home & Our Work from Flask API) ----------
  const portfolioGrid = document.getElementById("portfolio-projects");
  const homeProjectsGrid = document.getElementById("home-projects");

  function renderProjectCards(projects, isHome) {
    return projects
      .map(function (project) {
        const techTags = (project.technologies || [])
          .map(function (t) {
            return '<span class="tag tag--tech">' + escapeHtml(t) + "</span>";
          })
          .join("");
        const statusLabel = (project.status || "demonstration")
          .replace("_", " ")
          .replace(/\b\w/g, function (m) { return m.toUpperCase(); });
        const createdText = project.created_at
          ? new Date(project.created_at).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
          : "";
        const imgSrc = (project.image_url || "images/preview-website.svg").replace(/^\/+/, "");
        const actionHref = project.project_url || (isHome ? "/portfolio" : "/contact");
        const actionLabel = project.project_url ? "View Project" : (isHome ? "View details" : "Request similar solution");
        const externalAttrs = /^https?:\/\//i.test(actionHref) ? ' target="_blank" rel="noopener noreferrer"' : "";

        return (
          '<article class="card">' +
          '<div class="project-thumb">' +
          '<img src="/' + escapeHtml(imgSrc) + '" width="480" height="280" alt="' + escapeHtml(project.title) + ' preview">' +
          "</div>" +
          '<div class="tag-row">' +
          '<span class="tag">' + escapeHtml(project.category) + "</span>" +
          '<span class="tag tag--tech">' + escapeHtml(statusLabel) + "</span>" +
          "</div>" +
          "<h3>" + escapeHtml(project.title) + "</h3>" +
          "<p>" + escapeHtml(project.description) + "</p>" +
          (createdText ? '<div class="project-date">Added: ' + escapeHtml(createdText) + "</div>" : "") +
          (techTags ? '<div class="tag-row">' + techTags + "</div>" : "") +
          '<div class="card-actions">' +
          '<a class="btn btn-outline btn-sm" href="' + escapeHtml(actionHref) + '"' + externalAttrs + ">" + actionLabel + "</a>" +
          "</div>" +
          "</article>"
        );
      })
      .join("");
  }

  if ((portfolioGrid || homeProjectsGrid) && location.protocol !== "file:") {
    fetch("/api/projects")
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (data) {
        if (!data || !data.ok || !Array.isArray(data.projects) || data.projects.length === 0) {
          return;
        }
        if (portfolioGrid) {
          const notice = document.getElementById("portfolio-placeholder-notice");
          if (notice) notice.hidden = true;
          portfolioGrid.innerHTML = renderProjectCards(data.projects, false);
        }
        if (homeProjectsGrid) {
          const subtitle = document.getElementById("home-projects-subtitle");
          if (subtitle) subtitle.textContent = "Core software and AI products built by Agentix Labs.";
          homeProjectsGrid.innerHTML = renderProjectCards(data.projects.slice(0, 3), true);
        }
      })
      .catch(function () { });
  }

  // ---------- Client Testimonials ----------
  const homeTestimonials = document.getElementById("home-testimonials");
  const portfolioTestimonials = document.getElementById("portfolio-testimonials");

  function renderTestimonials(items) {
    if (!items || items.length === 0) {
      return '<div class="empty-banner">Client testimonials coming soon.</div>';
    }
    return (
      '<div class="grid grid--2">' +
      items
        .map(function (t) {
          const starsCount = Math.max(1, Math.min(5, Number(t.rating) || 5));
          const stars = "★".repeat(starsCount) + "☆".repeat(5 - starsCount);
          const roleLine = [t.client_designation, t.company_name].filter(Boolean).join(", ");
          const photoHtml = t.client_photo_url
            ? '<img class="client-avatar" src="/' + escapeHtml(t.client_photo_url.replace(/^\/+/, "")) + '" alt="' + escapeHtml(t.client_name) + '">'
            : "";

          return (
            '<figure class="card card--quote">' +
            '<div class="rating-stars" aria-label="Rated ' + starsCount + ' out of 5">' + stars + "</div>" +
            "<blockquote><p>\"" + escapeHtml(t.feedback) + "\"</p></blockquote>" +
            '<figcaption class="client-meta">' +
            photoHtml +
            "<div>" +
            '<div class="quote-by">' + escapeHtml(t.client_name) + "</div>" +
            (roleLine ? '<div style="font-size:0.88rem;color:var(--muted)">' + escapeHtml(roleLine) + "</div>" : "") +
            (t.review_date ? '<div style="font-size:0.8rem;color:var(--muted)">' + escapeHtml(t.review_date) + "</div>" : "") +
            "</div>" +
            "</figcaption>" +
            "</figure>"
          );
        })
        .join("") +
      "</div>"
    );
  }

  if ((homeTestimonials || portfolioTestimonials) && location.protocol !== "file:") {
    fetch("/api/testimonials")
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (data) {
        if (!data || !data.ok || !Array.isArray(data.testimonials)) return;
        const html = renderTestimonials(data.testimonials);
        if (homeTestimonials) homeTestimonials.innerHTML = html;
        if (portfolioTestimonials) portfolioTestimonials.innerHTML = html;
      })
      .catch(function () { });
  }

  // ---------- Contact form validation & Flask API submission ----------
  const form = document.getElementById("enquiry-form");
  if (form) {
    const statusBox = document.getElementById("form-status");
    const submitBtn = form.querySelector('button[type="submit"]');
    const defaultBtnText = submitBtn ? submitBtn.textContent : "Send Enquiry";

    const validators = {
      name: function (value) {
        return value.trim().length >= 2 || "Please enter your full name (at least 2 characters).";
      },
      email: function (value) {
        return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim()) || "Please enter a valid email address.";
      },
      phone: function (value) {
        const trimmed = value.trim();
        const digitsOnly = trimmed.replace(/\D/g, "");
        const validChars = /^[+()\d\s-]+$/.test(trimmed);
        return (validChars && digitsOnly.length >= 8 && digitsOnly.length <= 15) || "Please enter a valid phone number (8 to 15 digits).";
      },
      subject: function (value) {
        return value.trim().length >= 2 || "Please enter a subject (at least 2 characters).";
      },
      message: function (value) {
        return value.trim().length >= 10 || "Please enter at least 10 characters about your requirement.";
      }
    };

    const setFieldError = function (field, message) {
      const hasError = Boolean(message);
      const errorEl = document.getElementById(field.name + "-error");
      field.classList.toggle("is-invalid", hasError);
      field.setAttribute("aria-invalid", String(hasError));
      if (errorEl) {
        errorEl.textContent = message || "";
      }
    };

    const validateField = function (field) {
      const rule = validators[field.name];
      if (!rule) return true;

      const result = rule(field.value);
      const isValid = result === true;
      setFieldError(field, isValid ? "" : result);
      return isValid;
    };

    const formFields = Array.from(form.querySelectorAll("input:not([name='website_hp']), select, textarea"));

    formFields.forEach(function (field) {
      field.addEventListener("blur", function () {
        validateField(field);
      });

      const liveEvent = field.tagName === "SELECT" ? "change" : "input";
      field.addEventListener(liveEvent, function () {
        if (field.classList.contains("is-invalid")) {
          validateField(field);
        }
      });
    });

    // Preselect service & subject when navigated via ?service=<value>
    const requestedService = new URLSearchParams(location.search).get("service");
    if (requestedService && form.service) {
      const hasMatchingOption = Array.from(form.service.options).some(function (opt) {
        return opt.value === requestedService;
      });
      if (hasMatchingOption) {
        form.service.value = requestedService;
        if (form.subject && !form.subject.value) {
          const selectedText = form.service.options[form.service.selectedIndex].text;
          form.subject.value = "Enquiry regarding " + selectedText;
        }
      }
    }

    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const allValid = formFields.map(validateField).every(Boolean);

      if (!allValid) {
        statusBox.hidden = false;
        statusBox.className = "form-status error";
        statusBox.textContent = "Please fix the highlighted fields below and try again.";
        const firstInvalid = form.querySelector(".is-invalid");
        if (firstInvalid) {
          firstInvalid.focus();
        }
        return;
      }

      const payload = {
        name: form.name.value.trim(),
        email: form.email.value.trim(),
        phone: form.phone.value.trim(),
        subject: form.subject.value.trim(),
        service: form.service ? form.service.value : "other",
        message: form.message.value.trim(),
        website_hp: form.website_hp ? form.website_hp.value : ""
      };

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Sending...";
      }

      try {
        const response = await fetch("/api/contact", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const data = await response.json().catch(function () { return {}; });

        statusBox.hidden = false;
        if (response.ok && data.ok) {
          statusBox.className = "form-status success";
          statusBox.textContent = data.message || "Thank you! Your enquiry has been saved.";
          form.reset();
          formFields.forEach(function (field) {
            setFieldError(field, "");
            field.removeAttribute("aria-invalid");
          });
        } else {
          statusBox.className = "form-status error";
          statusBox.textContent = data.error || "Unable to submit your enquiry. Please try again.";
          if (data.errors && typeof data.errors === "object") {
            formFields.forEach(function (field) {
              if (data.errors[field.name]) {
                setFieldError(field, data.errors[field.name]);
              }
            });
            const firstInvalid = form.querySelector(".is-invalid");
            if (firstInvalid) firstInvalid.focus();
          }
        }
      } catch (_err) {
        statusBox.hidden = false;
        statusBox.className = "form-status error";
        statusBox.textContent = "Unable to connect to the server. Please check your connection and try again.";
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = defaultBtnText;
        }
      }
    });
  }
})();
