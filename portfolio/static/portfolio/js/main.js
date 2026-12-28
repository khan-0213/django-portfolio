document.addEventListener("DOMContentLoaded", function () {
    const nav = document.getElementById("siteNav");

    function onScroll() {
        if (nav) {
            nav.classList.toggle("is-scrolled", window.scrollY > 24);
        }
    }
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });

    // Bo'limlar paydo bo'lganda yumshoq animatsiya.
    const revealItems = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window && revealItems.length) {
        const revealObserver = new IntersectionObserver(
            function (entries, observer) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add("is-visible");
                        observer.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
        );
        revealItems.forEach(function (item) {
            revealObserver.observe(item);
        });
    } else {
        revealItems.forEach(function (item) {
            item.classList.add("is-visible");
        });
    }

    // Navbar'dagi faol bo'limni belgilash.
    // Havolalar boshqa sahifadan ham kelishi mumkin: "/#about" ko'rinishida.
    const sections = Array.from(document.querySelectorAll("section[id]"));
    const navLinks = Array.from(document.querySelectorAll(".site-nav .nav-link"));

    function linkSection(link) {
        const href = link.getAttribute("href") || "";
        const hashIndex = href.indexOf("#");
        return hashIndex === -1 ? null : href.slice(hashIndex + 1);
    }

    function setActiveLink(id) {
        navLinks.forEach(function (link) {
            const isActive = linkSection(link) === id;
            link.classList.toggle("active", isActive);
            if (isActive) {
                link.setAttribute("aria-current", "true");
            } else {
                link.removeAttribute("aria-current");
            }
        });
    }

    if ("IntersectionObserver" in window && sections.length && navLinks.length) {
        const sectionObserver = new IntersectionObserver(
            function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        setActiveLink(entry.target.id);
                    }
                });
            },
            { rootMargin: "-42% 0px -52% 0px", threshold: 0 }
        );
        sections.forEach(function (section) {
            sectionObserver.observe(section);
        });
    }

    // Mobil menyu ochilganda havolani bosgach uni yopish.
    const menu = document.getElementById("mainNav");
    if (menu && window.bootstrap) {
        navLinks.forEach(function (link) {
            link.addEventListener("click", function () {
                if (menu.classList.contains("show")) {
                    bootstrap.Collapse.getOrCreateInstance(menu).hide();
                }
            });
        });
    }

    // Rasm tanlanganda darhol ko'rsatish (profil va ish formalarida).
    document.querySelectorAll("[data-image-input]").forEach(function (input) {
        input.addEventListener("change", function () {
            const previewSelector = input.getAttribute("data-preview");
            const preview = previewSelector ? document.querySelector(previewSelector) : null;
            if (preview && input.files && input.files[0]) {
                preview.src = URL.createObjectURL(input.files[0]);
            }
        });
    });

    // Flash xabarlarni avtomatik yopish.
    if (window.bootstrap) {
        document.querySelectorAll(".flash-stack .alert").forEach(function (alert) {
            window.setTimeout(function () {
                bootstrap.Alert.getOrCreateInstance(alert).close();
            }, 6500);
        });
    }
});
