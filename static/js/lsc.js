/* lsc.js — small, dependency-free helpers for mobile nav + share component. */

(function () {
  "use strict";

  // -------- Mobile hamburger nav -----------------------------------------
  function setupNav() {
    var btn = document.querySelector("[data-nav-toggle]");
    var nav = document.querySelector("[data-nav]");
    var search = document.querySelector("[data-search-form]");
    if (!btn || !nav) return;

    btn.addEventListener("click", function () {
      var open = nav.getAttribute("data-open") === "true";
      nav.setAttribute("data-open", open ? "false" : "true");
      if (search) search.setAttribute("data-open", open ? "false" : "true");
      btn.setAttribute("aria-expanded", open ? "false" : "true");
    });
  }

  // -------- Share component ----------------------------------------------
  function setupShare() {
    var wraps = document.querySelectorAll(".share-wrap");
    if (!wraps.length) return;

    var openMenu = null;
    function close() {
      if (openMenu) {
        openMenu.setAttribute("data-open", "false");
        var t = openMenu.previousElementSibling;
        if (t && t.classList.contains("share-toggle"))
          t.setAttribute("aria-expanded", "false");
        openMenu = null;
      }
    }

    document.addEventListener("click", function (e) {
      if (!e.target.closest(".share-wrap")) close();
    });
    document.addEventListener("keyup", function (e) {
      if (e.key === "Escape") close();
    });

    wraps.forEach(function (wrap) {
      var toggle = wrap.querySelector(".share-toggle");
      var menu = wrap.querySelector(".share-menu");
      var copyBtn = wrap.querySelector('[data-share-action="copy"]');
      if (!toggle || !menu) return;

      var title = wrap.dataset.shareTitle || document.title;
      var url = wrap.dataset.shareUrl || window.location.href;
      var text = wrap.dataset.shareText || "";

      toggle.addEventListener("click", function (e) {
        e.stopPropagation();

        // On supported devices (iOS Safari, Android Chrome, recent desktop
        // Chrome/Edge, etc.) prefer the OS share sheet — that gives access
        // to AirDrop, Slack, Teams, iMessage, every installed app the user
        // is signed into. We still keep the dropdown as a fallback.
        if (typeof navigator.share === "function") {
          navigator.share({ title: title, text: text, url: url }).catch(function () {
            // User cancelled or share failed; fall through to dropdown.
            toggleMenu();
          });
          return;
        }
        toggleMenu();

        function toggleMenu() {
          if (openMenu === menu) {
            close();
            return;
          }
          close();
          menu.setAttribute("data-open", "true");
          toggle.setAttribute("aria-expanded", "true");
          openMenu = menu;
        }
      });

      if (copyBtn) {
        copyBtn.addEventListener("click", function () {
          var ok = function () {
            showToast("Link copied");
            close();
          };
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(url).then(ok).catch(legacyCopy);
          } else {
            legacyCopy();
          }
          function legacyCopy() {
            var ta = document.createElement("textarea");
            ta.value = url;
            ta.style.position = "fixed";
            ta.style.opacity = "0";
            document.body.appendChild(ta);
            ta.select();
            try { document.execCommand("copy"); ok(); }
            catch (e) { showToast("Couldn't copy automatically"); }
            document.body.removeChild(ta);
          }
        });
      }
    });
  }

  // -------- Toast ---------------------------------------------------------
  var toastEl = null, toastTimer = null;
  function showToast(msg) {
    if (!toastEl) {
      toastEl = document.createElement("div");
      toastEl.className = "share-toast";
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    toastEl.setAttribute("data-visible", "true");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toastEl.setAttribute("data-visible", "false");
    }, 1800);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      setupNav();
      setupShare();
    });
  } else {
    setupNav();
    setupShare();
  }
})();
